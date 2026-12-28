from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import Client, Company, Interaction, User


def apply_bootstrap_classes(form):
    """Aplica clases de estilo consistentes a todos los widgets del formulario."""
    for field in form.fields.values():
        widget = field.widget
        css_class = widget.attrs.get('class', '')
        if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect)):
            base = 'form-check-input'
        elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
            base = 'form-select'
        else:
            base = 'form-control'
        if base not in css_class:
            widget.attrs['class'] = f'{css_class} {base}'.strip()


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Usuario',
        widget=forms.TextInput(attrs={'placeholder': 'Tu nombre de usuario', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={'placeholder': 'Tu contraseña'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap_classes(self)


class UserRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=100, required=True, label='Nombre')
    last_name = forms.CharField(max_length=100, required=True, label='Apellidos')
    email = forms.EmailField(required=True, label='Correo electrónico')

    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'department',
            'job_title',
            'phone',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = [
            (User.Role.SALES, 'Comercial'),
            (User.Role.MANAGER, 'Gerente comercial'),
        ]
        apply_bootstrap_classes(self)


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'department', 'job_title')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap_classes(self)


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = (
            'name',
            'industry',
            'tax_id',
            'email',
            'phone',
            'website',
            'address',
            'city',
            'country',
            'notes',
        )
        widgets = {
            'tax_id': forms.TextInput(attrs={'placeholder': 'Ej. 30-71234567-8'}),
            'phone': forms.TextInput(attrs={'placeholder': '+54 11 4000-0000'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Información relevante de la empresa...'}),
            'website': forms.URLInput(attrs={'placeholder': 'https://ejemplo.com.ar'}),
            'email': forms.EmailInput(attrs={'placeholder': 'contacto@empresa.com.ar'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_bootstrap_classes(self)


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone',
            'position',
            'company',
            'sales_rep',
            'status',
            'estimated_value',
            'notes',
        )
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'cliente@empresa.com.ar'}),
            'phone': forms.TextInput(attrs={'placeholder': '+54 11 5555-0000'}),
            'position': forms.TextInput(attrs={'placeholder': 'Ej. Gerente de Compras'}),
            'estimated_value': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': 'Ej. 1500000.00'}),
            'notes': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Necesidades, contexto comercial, próximos pasos...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['company'].queryset = Company.objects.all().order_by('name')
        self.fields['company'].empty_label = '— Sin empresa asignada —'
        self.fields['sales_rep'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username')
        self.fields['sales_rep'].empty_label = '— Sin comercial asignado —'
        apply_bootstrap_classes(self)


class InteractionForm(forms.ModelForm):
    date = forms.DateTimeField(
        label='Fecha y hora',
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local'},
        ),
    )
    next_follow_up = forms.DateField(
        label='Próximo seguimiento',
        required=False,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'},
        ),
    )

    class Meta:
        model = Interaction
        fields = (
            'client',
            'user',
            'interaction_type',
            'subject',
            'date',
            'outcome',
            'next_follow_up',
            'summary',
        )
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Ej. Llamada de seguimiento de propuesta'}),
            'summary': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Resume los puntos tratados y acuerdos alcanzados...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].queryset = Client.objects.select_related('company').order_by('first_name', 'last_name')
        self.fields['user'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'last_name', 'username')
        if not self.instance.pk and 'date' not in self.initial:
            self.initial['date'] = timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M')
        apply_bootstrap_classes(self)


class QuickInteractionForm(forms.ModelForm):
    """Formulario rápido para registrar una interacción desde la ficha de un cliente."""

    date = forms.DateTimeField(
        label='Fecha y hora',
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local'},
        ),
    )
    next_follow_up = forms.DateField(
        label='Próximo seguimiento',
        required=False,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'},
        ),
    )

    class Meta:
        model = Interaction
        fields = ('interaction_type', 'subject', 'date', 'outcome', 'next_follow_up', 'summary')
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Asunto breve de la interacción'}),
            'summary': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Detalles de la conversación o actividad...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault('date', timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M'))
        apply_bootstrap_classes(self)
