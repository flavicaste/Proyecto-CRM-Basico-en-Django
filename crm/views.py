from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce, Concat, TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .exports import (
    export_clients_to_csv,
    export_clients_to_excel,
    export_interactions_to_csv,
    export_interactions_to_excel,
)
from .forms import (
    ClientForm,
    CompanyForm,
    InteractionForm,
    LoginForm,
    QuickInteractionForm,
    UserProfileForm,
    UserRegisterForm,
)
from .models import Client, Company, Interaction, User


# ---------------------------------------------------------------------------
# Helpers de filtrado reutilizados por vistas y exportaciones
# ---------------------------------------------------------------------------

def filter_clients_queryset(request):
    """Filtra clientes por búsqueda (nombre, email, empresa), estado, empresa y comercial."""
    qs = (
        Client.objects.select_related('company', 'sales_rep')
        .annotate(
            full_name_db=Concat('first_name', Value(' '), 'last_name'),
            interactions_count=Count('interactions', distinct=True),
        )
    )

    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    company_id = request.GET.get('company', '').strip()
    sales_rep_id = request.GET.get('sales_rep', '').strip()
    mine = request.GET.get('mine', '').strip()
    order = request.GET.get('order', '-created_at').strip()

    if q:
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(full_name_db__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(position__icontains=q)
            | Q(company__name__icontains=q)
        )

    if status:
        qs = qs.filter(status=status)

    if company_id.isdigit():
        qs = qs.filter(company_id=int(company_id))

    if mine == '1':
        qs = qs.filter(sales_rep=request.user)
    elif sales_rep_id == 'unassigned':
        qs = qs.filter(sales_rep__isnull=True)
    elif sales_rep_id.isdigit():
        qs = qs.filter(sales_rep_id=int(sales_rep_id))

    allowed_orders = {
        '-created_at': '-created_at',
        'name': 'first_name',
        '-value': '-estimated_value',
        'value': 'estimated_value',
    }
    qs = qs.order_by(allowed_orders.get(order, '-created_at'), 'last_name')

    filters = {
        'q': q,
        'status': status,
        'company': company_id,
        'sales_rep': sales_rep_id,
        'mine': mine,
        'order': order,
    }
    return qs, filters


def filter_interactions_queryset(request):
    """Filtra interacciones por búsqueda, tipo, resultado, comercial y cliente."""
    qs = Interaction.objects.select_related('client', 'client__company', 'user').annotate(
        client_full_name=Concat('client__first_name', Value(' '), 'client__last_name')
    )

    q = request.GET.get('q', '').strip()
    interaction_type = request.GET.get('type', '').strip()
    outcome = request.GET.get('outcome', '').strip()
    user_id = request.GET.get('user', '').strip()
    client_id = request.GET.get('client', '').strip()
    mine = request.GET.get('mine', '').strip()

    if q:
        qs = qs.filter(
            Q(subject__icontains=q)
            | Q(summary__icontains=q)
            | Q(client__first_name__icontains=q)
            | Q(client__last_name__icontains=q)
            | Q(client_full_name__icontains=q)
            | Q(client__email__icontains=q)
            | Q(client__company__name__icontains=q)
        )

    if interaction_type:
        qs = qs.filter(interaction_type=interaction_type)

    if outcome:
        qs = qs.filter(outcome=outcome)

    if mine == '1':
        qs = qs.filter(user=request.user)
    elif user_id.isdigit():
        qs = qs.filter(user_id=int(user_id))

    if client_id.isdigit():
        qs = qs.filter(client_id=int(client_id))

    filters = {
        'q': q,
        'type': interaction_type,
        'outcome': outcome,
        'user': user_id,
        'client': client_id,
        'mine': mine,
    }
    return qs.order_by('-date', '-created_at'), filters


# ---------------------------------------------------------------------------
# Autenticación y perfil
# ---------------------------------------------------------------------------

class CRMLoginView(LoginView):
    template_name = 'crm/auth/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True


class CRMLogoutView(LogoutView):
    next_page = 'crm:login'


def register_view(request):
    if request.user.is_authenticated:
        return redirect('crm:dashboard')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'¡Bienvenido/a, {user.display_name}! Tu cuenta comercial está lista.')
            return redirect('crm:dashboard')
    else:
        form = UserRegisterForm()

    return render(request, 'crm/auth/register.html', {'form': form})


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tu perfil comercial se ha actualizado correctamente.')
            return redirect('crm:profile')
    else:
        form = UserProfileForm(instance=request.user)

    my_clients = Client.objects.filter(sales_rep=request.user).select_related('company')
    my_interactions_count = Interaction.objects.filter(user=request.user).count()
    my_pipeline = my_clients.aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']

    return render(request, 'crm/profile.html', {
        'form': form,
        'my_clients_count': my_clients.count(),
        'my_interactions_count': my_interactions_count,
        'my_pipeline': my_pipeline,
    })


# ---------------------------------------------------------------------------
# Dashboard y Estadísticas
# ---------------------------------------------------------------------------

def _build_statistics_payload():
    """Genera los datos estructurados para gráficos de Chart.js y KPIs."""
    total_clients = Client.objects.count()
    active_clients = Client.objects.filter(status=Client.Status.ACTIVE).count()
    negotiation_clients = Client.objects.filter(status=Client.Status.NEGOTIATION).count()
    total_companies = Company.objects.count()
    total_interactions = Interaction.objects.count()

    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_interactions_count = Interaction.objects.filter(date__gte=thirty_days_ago).count()

    total_pipeline = Client.objects.aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']
    active_revenue = Client.objects.filter(status=Client.Status.ACTIVE).aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']

    conversion_rate = round((active_clients / total_clients) * 100, 1) if total_clients else 0

    # Clientes por estado
    status_counts_map = {
        row['status']: row['total']
        for row in Client.objects.values('status').annotate(total=Count('id'))
    }
    status_labels = [label for _, label in Client.Status.choices]
    status_data = [status_counts_map.get(code, 0) for code, _ in Client.Status.choices]

    # Interacciones por tipo
    type_counts_map = {
        row['interaction_type']: row['total']
        for row in Interaction.objects.values('interaction_type').annotate(total=Count('id'))
    }
    type_labels = [label for _, label in Interaction.InteractionType.choices]
    type_data = [type_counts_map.get(code, 0) for code, _ in Interaction.InteractionType.choices]

    # Interacciones por resultado
    outcome_counts_map = {
        row['outcome']: row['total']
        for row in Interaction.objects.values('outcome').annotate(total=Count('id'))
    }
    outcome_labels = [label for _, label in Interaction.Outcome.choices]
    outcome_data = [outcome_counts_map.get(code, 0) for code, _ in Interaction.Outcome.choices]

    # Rendimiento por comercial
    reps_qs = (
        User.objects.filter(is_active=True)
        .annotate(
            clients_count=Count('clients', distinct=True),
            active_clients_count=Count('clients', filter=Q(clients__status=Client.Status.ACTIVE), distinct=True),
            interactions_count=Count('interactions', distinct=True),
            pipeline_value=Coalesce(Sum('clients__estimated_value'), Value(0), output_field=DecimalField()),
        )
        .order_by('-pipeline_value', '-clients_count')
    )
    rep_labels = [rep.display_name for rep in reps_qs]
    rep_clients = [rep.clients_count for rep in reps_qs]
    rep_values = [float(rep.pipeline_value) for rep in reps_qs]

    # Top 6 empresas por valor estimado
    top_companies = (
        Company.objects.annotate(
            clients_count=Count('clients', distinct=True),
            pipeline_value=Coalesce(Sum('clients__estimated_value'), Value(0), output_field=DecimalField()),
        )
        .filter(clients_count__gt=0)
        .order_by('-pipeline_value', '-clients_count')[:6]
    )
    company_labels = [c.name for c in top_companies]
    company_values = [float(c.pipeline_value) for c in top_companies]

    # Evolución mensual de interacciones (últimos 6 meses)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_qs = (
        Interaction.objects.filter(date__gte=six_months_ago)
        .annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(total=Count('id'))
        .order_by('month')
    )
    month_names = {
        1: 'Ene', 2: 'Feb', 3: 'Mar', 4: 'Abr', 5: 'May', 6: 'Jun',
        7: 'Jul', 8: 'Ago', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dic',
    }
    monthly_labels = [
        f"{month_names[row['month'].month]} {row['month'].year}"
        for row in monthly_qs if row['month']
    ]
    monthly_data = [row['total'] for row in monthly_qs if row['month']]

    return {
        'kpis': {
            'total_clients': total_clients,
            'active_clients': active_clients,
            'negotiation_clients': negotiation_clients,
            'total_companies': total_companies,
            'total_interactions': total_interactions,
            'recent_interactions_count': recent_interactions_count,
            'total_pipeline': total_pipeline,
            'active_revenue': active_revenue,
            'conversion_rate': conversion_rate,
        },
        'reps_summary': reps_qs,
        'top_companies': top_companies,
        'chart_data': {
            'status': {'labels': status_labels, 'data': status_data},
            'interaction_types': {'labels': type_labels, 'data': type_data},
            'outcomes': {'labels': outcome_labels, 'data': outcome_data},
            'reps': {'labels': rep_labels, 'clients': rep_clients, 'values': rep_values},
            'companies': {'labels': company_labels, 'values': company_values},
            'monthly': {'labels': monthly_labels, 'data': monthly_data},
        },
    }


@login_required
def dashboard_view(request):
    stats = _build_statistics_payload()
    today = timezone.localdate()

    recent_clients = Client.objects.select_related('company', 'sales_rep').order_by('-created_at')[:5]
    recent_interactions = Interaction.objects.select_related('client', 'client__company', 'user').order_by('-date')[:6]
    upcoming_follow_ups = (
        Interaction.objects.select_related('client', 'client__company', 'user')
        .filter(next_follow_up__isnull=False, next_follow_up__gte=today)
        .order_by('next_follow_up')[:5]
    )
    my_clients_count = Client.objects.filter(sales_rep=request.user).count()

    return render(request, 'crm/dashboard.html', {
        'kpis': stats['kpis'],
        'chart_data': stats['chart_data'],
        'recent_clients': recent_clients,
        'recent_interactions': recent_interactions,
        'upcoming_follow_ups': upcoming_follow_ups,
        'my_clients_count': my_clients_count,
    })


@login_required
def statistics_view(request):
    stats = _build_statistics_payload()
    return render(request, 'crm/statistics.html', {
        'kpis': stats['kpis'],
        'reps_summary': stats['reps_summary'],
        'top_companies': stats['top_companies'],
        'chart_data': stats['chart_data'],
    })


# ---------------------------------------------------------------------------
# CRUD Clientes
# ---------------------------------------------------------------------------

@login_required
def client_list_view(request):
    clients_qs, filters = filter_clients_queryset(request)
    total_filtered = clients_qs.count()
    filtered_pipeline = clients_qs.aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']

    paginator = Paginator(clients_qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'crm/clients/list.html', {
        'page_obj': page_obj,
        'filters': filters,
        'query_string': query_params.urlencode(),
        'total_filtered': total_filtered,
        'filtered_pipeline': filtered_pipeline,
        'statuses': Client.Status.choices,
        'companies': Company.objects.order_by('name'),
        'sales_reps': User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username'),
    })


@login_required
def client_detail_view(request, pk):
    client = get_object_or_404(
        Client.objects.select_related('company', 'sales_rep'),
        pk=pk,
    )

    if request.method == 'POST':
        quick_form = QuickInteractionForm(request.POST)
        if quick_form.is_valid():
            interaction = quick_form.save(commit=False)
            interaction.client = client
            interaction.user = request.user
            interaction.save()
            messages.success(request, 'Interacción registrada en el historial del cliente.')
            return redirect('crm:client_detail', pk=client.pk)
    else:
        quick_form = QuickInteractionForm()

    interactions = client.interactions.select_related('user').order_by('-date', '-created_at')

    return render(request, 'crm/clients/detail.html', {
        'client': client,
        'interactions': interactions,
        'quick_form': quick_form,
    })


@login_required
def client_create_view(request):
    initial = {'sales_rep': request.user.pk}
    company_param = request.GET.get('company')
    rep_param = request.GET.get('sales_rep')
    if company_param and company_param.isdigit():
        initial['company'] = int(company_param)
    if rep_param and rep_param.isdigit():
        initial['sales_rep'] = int(rep_param)

    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Cliente "{client.full_name}" creado correctamente.')
            return redirect('crm:client_detail', pk=client.pk)
    else:
        form = ClientForm(initial=initial)

    return render(request, 'crm/clients/form.html', {
        'form': form,
        'title': 'Nuevo cliente',
        'submit_label': 'Guardar cliente',
    })


@login_required
def client_update_view(request, pk):
    client = get_object_or_404(Client, pk=pk)

    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Cliente "{client.full_name}" actualizado correctamente.')
            return redirect('crm:client_detail', pk=client.pk)
    else:
        form = ClientForm(instance=client)

    return render(request, 'crm/clients/form.html', {
        'form': form,
        'client': client,
        'title': f'Editar cliente: {client.full_name}',
        'submit_label': 'Guardar cambios',
    })


@login_required
def client_delete_view(request, pk):
    client = get_object_or_404(Client.objects.select_related('company', 'sales_rep'), pk=pk)

    if request.method == 'POST':
        name = client.full_name
        client.delete()
        messages.success(request, f'El cliente "{name}" ha sido eliminado.')
        return redirect('crm:client_list')

    return render(request, 'crm/clients/confirm_delete.html', {
        'client': client,
        'interactions_count': client.interactions.count(),
    })


# ---------------------------------------------------------------------------
# CRUD Interacciones
# ---------------------------------------------------------------------------

@login_required
def interaction_list_view(request):
    interactions_qs, filters = filter_interactions_queryset(request)
    total_filtered = interactions_qs.count()

    paginator = Paginator(interactions_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'crm/interactions/list.html', {
        'page_obj': page_obj,
        'filters': filters,
        'query_string': query_params.urlencode(),
        'total_filtered': total_filtered,
        'interaction_types': Interaction.InteractionType.choices,
        'outcomes': Interaction.Outcome.choices,
        'sales_reps': User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username'),
        'clients': Client.objects.order_by('first_name', 'last_name'),
    })


@login_required
def interaction_create_view(request):
    initial = {'user': request.user.pk}
    client_param = request.GET.get('client')
    if client_param and client_param.isdigit():
        initial['client'] = int(client_param)

    if request.method == 'POST':
        form = InteractionForm(request.POST)
        if form.is_valid():
            interaction = form.save()
            messages.success(request, 'Interacción registrada correctamente.')
            if request.GET.get('next') == 'client':
                return redirect('crm:client_detail', pk=interaction.client_id)
            return redirect('crm:interaction_list')
    else:
        form = InteractionForm(initial=initial)

    return render(request, 'crm/interactions/form.html', {
        'form': form,
        'title': 'Registrar interacción',
        'submit_label': 'Guardar interacción',
    })


@login_required
def interaction_update_view(request, pk):
    interaction = get_object_or_404(Interaction, pk=pk)

    if request.method == 'POST':
        form = InteractionForm(request.POST, instance=interaction)
        if form.is_valid():
            interaction = form.save()
            messages.success(request, 'Interacción actualizada correctamente.')
            return redirect('crm:client_detail', pk=interaction.client_id)
    else:
        form = InteractionForm(instance=interaction)

    return render(request, 'crm/interactions/form.html', {
        'form': form,
        'interaction': interaction,
        'title': f'Editar interacción: {interaction.subject}',
        'submit_label': 'Guardar cambios',
    })


@login_required
def interaction_delete_view(request, pk):
    interaction = get_object_or_404(
        Interaction.objects.select_related('client', 'user'),
        pk=pk,
    )

    if request.method == 'POST':
        client_id = interaction.client_id
        interaction.delete()
        messages.success(request, 'Interacción eliminada correctamente.')
        if request.GET.get('next') == 'client':
            return redirect('crm:client_detail', pk=client_id)
        return redirect('crm:interaction_list')

    return render(request, 'crm/interactions/confirm_delete.html', {
        'interaction': interaction,
    })


# ---------------------------------------------------------------------------
# CRUD Empresas
# ---------------------------------------------------------------------------

@login_required
def company_list_view(request):
    qs = Company.objects.annotate(
        clients_count=Count('clients', distinct=True),
        pipeline_value=Coalesce(Sum('clients__estimated_value'), Value(0), output_field=DecimalField()),
    )

    q = request.GET.get('q', '').strip()
    industry = request.GET.get('industry', '').strip()

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(industry__icontains=q)
            | Q(city__icontains=q)
            | Q(email__icontains=q)
            | Q(tax_id__icontains=q)
        )
    if industry:
        qs = qs.filter(industry=industry)

    paginator = Paginator(qs.order_by('name'), 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'crm/companies/list.html', {
        'page_obj': page_obj,
        'q': q,
        'industry': industry,
        'industries': Company.Industry.choices,
        'total_filtered': qs.count(),
    })


@login_required
def company_detail_view(request, pk):
    company = get_object_or_404(Company, pk=pk)
    clients = company.clients.select_related('sales_rep').annotate(
        interactions_count=Count('interactions', distinct=True)
    )
    total_pipeline = clients.aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']
    recent_interactions = (
        Interaction.objects.filter(client__company=company)
        .select_related('client', 'user')
        .order_by('-date')[:8]
    )

    return render(request, 'crm/companies/detail.html', {
        'company': company,
        'clients': clients,
        'total_pipeline': total_pipeline,
        'recent_interactions': recent_interactions,
    })


@login_required
def company_create_view(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            company = form.save()
            messages.success(request, f'Empresa "{company.name}" creada correctamente.')
            return redirect('crm:company_detail', pk=company.pk)
    else:
        form = CompanyForm()

    return render(request, 'crm/companies/form.html', {
        'form': form,
        'title': 'Nueva empresa',
        'submit_label': 'Guardar empresa',
    })


@login_required
def company_update_view(request, pk):
    company = get_object_or_404(Company, pk=pk)

    if request.method == 'POST':
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            company = form.save()
            messages.success(request, f'Empresa "{company.name}" actualizada correctamente.')
            return redirect('crm:company_detail', pk=company.pk)
    else:
        form = CompanyForm(instance=company)

    return render(request, 'crm/companies/form.html', {
        'form': form,
        'company': company,
        'title': f'Editar empresa: {company.name}',
        'submit_label': 'Guardar cambios',
    })


@login_required
def company_delete_view(request, pk):
    company = get_object_or_404(Company, pk=pk)

    if request.method == 'POST':
        name = company.name
        company.delete()
        messages.success(request, f'La empresa "{name}" ha sido eliminada.')
        return redirect('crm:company_list')

    return render(request, 'crm/companies/confirm_delete.html', {
        'company': company,
        'clients_count': company.clients.count(),
    })


# ---------------------------------------------------------------------------
# Comerciales (Relación Comercial <-> Clientes)
# ---------------------------------------------------------------------------

@login_required
def sales_rep_list_view(request):
    reps = (
        User.objects.filter(is_active=True)
        .annotate(
            clients_count=Count('clients', distinct=True),
            active_clients_count=Count('clients', filter=Q(clients__status=Client.Status.ACTIVE), distinct=True),
            interactions_count=Count('interactions', distinct=True),
            pipeline_value=Coalesce(Sum('clients__estimated_value'), Value(0), output_field=DecimalField()),
        )
        .order_by('-pipeline_value', '-clients_count', 'first_name')
    )
    return render(request, 'crm/sales_reps/list.html', {'reps': reps})


@login_required
def sales_rep_detail_view(request, pk):
    rep = get_object_or_404(User, pk=pk)
    clients = rep.clients.select_related('company').annotate(
        interactions_count=Count('interactions', distinct=True)
    )
    interactions = rep.interactions.select_related('client', 'client__company').order_by('-date')[:10]
    total_pipeline = clients.aggregate(
        total=Coalesce(Sum('estimated_value'), Value(0), output_field=DecimalField())
    )['total']
    active_count = clients.filter(status=Client.Status.ACTIVE).count()

    return render(request, 'crm/sales_reps/detail.html', {
        'rep': rep,
        'clients': clients,
        'interactions': interactions,
        'total_pipeline': total_pipeline,
        'active_count': active_count,
    })


# ---------------------------------------------------------------------------
# Exportación a CSV y Excel
# ---------------------------------------------------------------------------

@login_required
def export_clients_csv_view(request):
    clients_qs, _ = filter_clients_queryset(request)
    return export_clients_to_csv(clients_qs)


@login_required
def export_clients_excel_view(request):
    clients_qs, _ = filter_clients_queryset(request)
    return export_clients_to_excel(clients_qs)


@login_required
def export_interactions_csv_view(request):
    interactions_qs, _ = filter_interactions_queryset(request)
    return export_interactions_to_csv(interactions_qs)


@login_required
def export_interactions_excel_view(request):
    interactions_qs, _ = filter_interactions_queryset(request)
    return export_interactions_to_excel(interactions_qs)
