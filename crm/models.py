from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils import timezone


class User(AbstractUser):
    """Usuario del sistema CRM (comercial, gerente comercial o administrador)."""

    class Role(models.TextChoices):
        SALES = 'sales', 'Comercial'
        MANAGER = 'manager', 'Gerente comercial'
        ADMIN = 'admin', 'Administrador'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.SALES,
        verbose_name='Rol',
    )
    phone = models.CharField(max_length=30, blank=True, verbose_name='Teléfono')
    department = models.CharField(
        max_length=100,
        blank=True,
        default='Ventas',
        verbose_name='Departamento',
    )
    job_title = models.CharField(
        max_length=100,
        blank=True,
        default='Ejecutivo Comercial',
        verbose_name='Cargo',
    )

    class Meta:
        verbose_name = 'Comercial / Usuario'
        verbose_name_plural = 'Comerciales / Usuarios'
        ordering = ['first_name', 'last_name', 'username']

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        full = self.get_full_name().strip()
        return full if full else self.username

    @property
    def initials(self):
        parts = self.display_name.split()
        if len(parts) >= 2:
            return f'{parts[0][0]}{parts[1][0]}'.upper()
        return self.display_name[:2].upper()

    @property
    def is_manager_or_admin(self):
        return self.is_superuser or self.role in (self.Role.MANAGER, self.Role.ADMIN)


class Company(models.Model):
    """Empresa asociada a uno o varios clientes."""

    class Industry(models.TextChoices):
        TECH = 'Tecnología', 'Tecnología'
        SERVICES = 'Servicios', 'Servicios'
        RETAIL = 'Retail y Comercio', 'Retail y Comercio'
        FINANCE = 'Finanzas', 'Finanzas'
        HEALTH = 'Salud', 'Salud'
        EDUCATION = 'Educación', 'Educación'
        INDUSTRY = 'Industria y Logística', 'Industria y Logística'
        CONSULTING = 'Consultoría', 'Consultoría'
        MARKETING = 'Marketing y Medios', 'Marketing y Medios'
        OTHER = 'Otro', 'Otro'

    name = models.CharField(
        max_length=160,
        unique=True,
        verbose_name='Nombre de la empresa',
    )
    industry = models.CharField(
        max_length=60,
        choices=Industry.choices,
        default=Industry.TECH,
        verbose_name='Sector',
    )
    tax_id = models.CharField(max_length=40, blank=True, verbose_name='CUIT')
    email = models.EmailField(blank=True, verbose_name='Email corporativo')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Teléfono')
    website = models.URLField(blank=True, verbose_name='Sitio web')
    address = models.CharField(max_length=255, blank=True, verbose_name='Dirección')
    city = models.CharField(max_length=100, blank=True, verbose_name='Ciudad')
    country = models.CharField(
        max_length=100,
        blank=True,
        default='Argentina',
        verbose_name='País',
    )
    notes = models.TextField(blank=True, verbose_name='Notas')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de alta')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('crm:company_detail', kwargs={'pk': self.pk})


class Client(models.Model):
    """Cliente comercial vinculado a una empresa y a un comercial responsable."""

    class Status(models.TextChoices):
        LEAD = 'lead', 'Lead'
        PROSPECT = 'prospect', 'Prospecto'
        NEGOTIATION = 'negotiation', 'En negociación'
        ACTIVE = 'active', 'Cliente activo'
        INACTIVE = 'inactive', 'Inactivo'

    first_name = models.CharField(max_length=100, verbose_name='Nombre')
    last_name = models.CharField(max_length=100, verbose_name='Apellidos')
    email = models.EmailField(unique=True, verbose_name='Correo electrónico')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Teléfono')
    position = models.CharField(max_length=120, blank=True, verbose_name='Cargo')
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clients',
        verbose_name='Empresa',
    )
    sales_rep = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clients',
        verbose_name='Comercial asignado',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.LEAD,
        verbose_name='Estado',
    )
    estimated_value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        verbose_name='Valor estimado ($ ARS)',
    )
    notes = models.TextField(blank=True, verbose_name='Notas comerciales')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['first_name', 'last_name']),
            models.Index(fields=['email']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse('crm:client_detail', kwargs={'pk': self.pk})

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def initials(self):
        first = self.first_name[0] if self.first_name else ''
        last = self.last_name[0] if self.last_name else ''
        return f'{first}{last}'.upper() or 'CL'


class Interaction(models.Model):
    """Registro de interacción comercial con un cliente."""

    class InteractionType(models.TextChoices):
        CALL = 'call', 'Llamada'
        EMAIL = 'email', 'Correo electrónico'
        MEETING = 'meeting', 'Reunión'
        DEMO = 'demo', 'Demostración'
        PROPOSAL = 'proposal', 'Propuesta enviada'
        NOTE = 'note', 'Nota interna'

    class Outcome(models.TextChoices):
        POSITIVE = 'positive', 'Positivo'
        PENDING = 'pending', 'Pendiente de seguimiento'
        NEUTRAL = 'neutral', 'Neutral'
        NEGATIVE = 'negative', 'Negativo'

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='interactions',
        verbose_name='Cliente',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='interactions',
        verbose_name='Comercial',
    )
    interaction_type = models.CharField(
        max_length=20,
        choices=InteractionType.choices,
        default=InteractionType.CALL,
        verbose_name='Tipo de interacción',
    )
    subject = models.CharField(max_length=180, verbose_name='Asunto')
    summary = models.TextField(verbose_name='Resumen / Detalles')
    date = models.DateTimeField(default=timezone.now, verbose_name='Fecha y hora')
    outcome = models.CharField(
        max_length=20,
        choices=Outcome.choices,
        default=Outcome.PENDING,
        verbose_name='Resultado',
    )
    next_follow_up = models.DateField(
        null=True,
        blank=True,
        verbose_name='Próximo seguimiento',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Creada el')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Actualizada el')

    class Meta:
        verbose_name = 'Interacción'
        verbose_name_plural = 'Interacciones'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['-date']),
            models.Index(fields=['interaction_type']),
            models.Index(fields=['outcome']),
        ]

    def __str__(self):
        return f'{self.get_interaction_type_display()} - {self.client.full_name}: {self.subject}'

    def get_absolute_url(self):
        return reverse('crm:client_detail', kwargs={'pk': self.client_id})
