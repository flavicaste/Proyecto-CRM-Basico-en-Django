from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from crm.models import Client, Company, Interaction, User


class Command(BaseCommand):
    help = 'Carga datos iniciales realistas para el CRM Básico (comerciales, empresas, clientes e interacciones).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--if-empty',
            action='store_true',
            help='Solo inserta datos si todavía no existen clientes en la base de datos.',
        )

    def handle(self, *args, **options):
        if options['if_empty'] and Client.objects.exists():
            self.stdout.write(self.style.WARNING('La base de datos ya contiene datos. Se omite seed_crm.'))
            return

        # 1. Comerciales / Usuarios
        users_data = [
            {
                'username': 'admin',
                'first_name': 'Laura',
                'last_name': 'Mendoza',
                'email': 'laura.mendoza@crmbasico.com',
                'role': User.Role.ADMIN,
                'department': 'Dirección Comercial',
                'job_title': 'Directora de Ventas',
                'phone': '+34 600 111 222',
                'is_staff': True,
                'is_superuser': True,
                'password': 'Admin1234!',
            },
            {
                'username': 'carlos.ruiz',
                'first_name': 'Carlos',
                'last_name': 'Ruiz',
                'email': 'carlos.ruiz@crmbasico.com',
                'role': User.Role.MANAGER,
                'department': 'Ventas B2B',
                'job_title': 'Gerente de Cuentas',
                'phone': '+34 611 222 333',
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo1234!',
            },
            {
                'username': 'sofia.navarro',
                'first_name': 'Sofía',
                'last_name': 'Navarro',
                'email': 'sofia.navarro@crmbasico.com',
                'role': User.Role.SALES,
                'department': 'Ventas B2B',
                'job_title': 'Ejecutiva Comercial Senior',
                'phone': '+34 622 333 444',
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo1234!',
            },
            {
                'username': 'diego.castro',
                'first_name': 'Diego',
                'last_name': 'Castro',
                'email': 'diego.castro@crmbasico.com',
                'role': User.Role.SALES,
                'department': 'Expansión',
                'job_title': 'Ejecutivo Comercial',
                'phone': '+34 633 444 555',
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo1234!',
            },
        ]

        users = {}
        for udata in users_data:
            password = udata.pop('password')
            user, created = User.objects.get_or_create(
                username=udata['username'],
                defaults=udata,
            )
            if created:
                user.set_password(password)
                user.save()
            users[user.username] = user

        # 2. Empresas
        companies_data = [
            {
                'name': 'NovaTech Solutions S.L.',
                'industry': Company.Industry.TECH,
                'tax_id': 'B87451230',
                'email': 'info@novatech.es',
                'phone': '+34 910 234 567',
                'website': 'https://novatech.example.com',
                'city': 'Madrid',
                'country': 'España',
                'notes': 'Empresa de software empresarial con 120 empleados.',
            },
            {
                'name': 'Logística Ibérica Express',
                'industry': Company.Industry.INDUSTRY,
                'tax_id': 'B64128945',
                'email': 'contacto@logisticaiberica.es',
                'phone': '+34 932 890 123',
                'website': 'https://logisticaiberica.example.com',
                'city': 'Barcelona',
                'country': 'España',
                'notes': 'Operador logístico nacional interesado en automatización.',
            },
            {
                'name': 'Clínica Salud Integral',
                'industry': Company.Industry.HEALTH,
                'tax_id': 'B46908712',
                'email': 'administracion@saludintegral.es',
                'phone': '+34 963 451 200',
                'website': 'https://saludintegral.example.com',
                'city': 'Valencia',
                'country': 'España',
                'notes': 'Red de 4 centros médicos privados.',
            },
            {
                'name': 'Finanzas Horizonte S.A.',
                'industry': Company.Industry.FINANCE,
                'tax_id': 'A28341098',
                'email': 'clientes@horizontefinanzas.es',
                'phone': '+34 915 778 900',
                'website': 'https://horizontefinanzas.example.com',
                'city': 'Madrid',
                'country': 'España',
                'notes': 'Asesoría financiera y gestión patrimonial.',
            },
            {
                'name': 'Mercado Verde Retail',
                'industry': Company.Industry.RETAIL,
                'tax_id': 'B41239876',
                'email': 'compras@mercadoverde.es',
                'phone': '+34 954 321 876',
                'website': 'https://mercadoverde.example.com',
                'city': 'Sevilla',
                'country': 'España',
                'notes': 'Cadena de supermercados ecológicos en expansión.',
            },
            {
                'name': 'Impulso Digital Agency',
                'industry': Company.Industry.MARKETING,
                'tax_id': 'B48912034',
                'email': 'hola@impulsodigital.es',
                'phone': '+34 944 123 456',
                'website': 'https://impulsodigital.example.com',
                'city': 'Bilbao',
                'country': 'España',
                'notes': 'Agencia de performance marketing y diseño web.',
            },
        ]

        companies = {}
        for cdata in companies_data:
            company, _ = Company.objects.get_or_create(name=cdata['name'], defaults=cdata)
            companies[company.name] = company

        # 3. Clientes
        clients_data = [
            ('Marta', 'Serrano', 'marta.serrano@novatech.es', '+34 650 101 201', 'CTO', 'NovaTech Solutions S.L.', 'sofia.navarro', Client.Status.ACTIVE, Decimal('24500.00'), 'Contrato anual de licencias y soporte premium.'),
            ('Javier', 'Domínguez', 'j.dominguez@novatech.es', '+34 650 101 202', 'Director de Operaciones', 'NovaTech Solutions S.L.', 'sofia.navarro', Client.Status.NEGOTIATION, Decimal('14200.00'), 'Evaluando módulo adicional para su sede de Lisboa.'),
            ('Elena', 'Vázquez', 'elena.vazquez@logisticaiberica.es', '+34 651 202 301', 'Directora de Compras', 'Logística Ibérica Express', 'carlos.ruiz', Client.Status.ACTIVE, Decimal('32000.00'), 'Cliente estratégico desde el último trimestre.'),
            ('Andrés', 'Ortega', 'a.ortega@logisticaiberica.es', '+34 651 202 302', 'Jefe de Flota', 'Logística Ibérica Express', 'carlos.ruiz', Client.Status.PROSPECT, Decimal('8500.00'), 'Interesado en reportes automatizados de rutas.'),
            ('Patricia', 'Gil', 'patricia.gil@saludintegral.es', '+34 652 303 401', 'Gerente General', 'Clínica Salud Integral', 'diego.castro', Client.Status.NEGOTIATION, Decimal('18900.00'), 'Propuesta económica enviada; pendiente de junta directiva.'),
            ('Roberto', 'Iglesias', 'roberto.iglesias@horizontefinanzas.es', '+34 653 404 501', 'Socio Director', 'Finanzas Horizonte S.A.', 'carlos.ruiz', Client.Status.ACTIVE, Decimal('41000.00'), 'Renovación prevista para el próximo semestre.'),
            ('Lucía', 'Peña', 'lucia.pena@horizontefinanzas.es', '+34 653 404 502', 'Responsable de Cumplimiento', 'Finanzas Horizonte S.A.', 'laura.mendoza' if 'laura.mendoza' in users else 'admin', Client.Status.LEAD, Decimal('9600.00'), 'Solicitó información a través de la web corporativa.'),
            ('Miguel', 'Herrera', 'miguel.herrera@mercadoverde.es', '+34 654 505 601', 'Director Comercial', 'Mercado Verde Retail', 'sofia.navarro', Client.Status.ACTIVE, Decimal('16400.00'), 'Muy satisfecho con la implantación inicial.'),
            ('Carmen', 'Ramos', 'carmen.ramos@mercadoverde.es', '+34 654 505 602', 'Responsable de Expansión', 'Mercado Verde Retail', 'diego.castro', Client.Status.PROSPECT, Decimal('11200.00'), 'Quiere integrar nuevas tiendas de Andalucía.'),
            ('David', 'Molina', 'david.molina@impulsodigital.es', '+34 655 606 701', 'CEO', 'Impulso Digital Agency', 'diego.castro', Client.Status.LEAD, Decimal('6800.00'), 'Primer contacto en feria sectorial.'),
            ('Nuria', 'Blanco', 'nuria.blanco@impulsodigital.es', '+34 655 606 702', 'Directora de Cuentas', 'Impulso Digital Agency', 'sofia.navarro', Client.Status.NEGOTIATION, Decimal('12500.00'), 'Demo completada con excelente feedback.'),
            ('Fernando', 'Suárez', 'fernando.suarez@consultoria-independiente.es', '+34 656 707 801', 'Consultor Independiente', None, 'admin', Client.Status.INACTIVE, Decimal('3500.00'), 'Proyecto pausado temporalmente hasta Q3.'),
        ]

        clients = {}
        for first, last, email, phone, pos, comp_name, rep_username, status, val, notes in clients_data:
            client, _ = Client.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': first,
                    'last_name': last,
                    'phone': phone,
                    'position': pos,
                    'company': companies.get(comp_name) if comp_name else None,
                    'sales_rep': users.get(rep_username),
                    'status': status,
                    'estimated_value': val,
                    'notes': notes,
                },
            )
            clients[email] = client

        # 4. Interacciones repartidas en los últimos meses para enriquecer estadísticas
        now = timezone.now()
        today = timezone.localdate()
        interactions_data = [
            ('marta.serrano@novatech.es', 'sofia.navarro', Interaction.InteractionType.MEETING, 'Reunión de cierre anual', 'Se revisaron métricas de uso y se acordó ampliar 15 licencias.', now - timedelta(days=95), Interaction.Outcome.POSITIVE, None),
            ('marta.serrano@novatech.es', 'sofia.navarro', Interaction.InteractionType.CALL, 'Seguimiento trimestral', 'Todo funciona correctamente; preguntan por integración API.', now - timedelta(days=12), Interaction.Outcome.POSITIVE, today + timedelta(days=14)),
            ('j.dominguez@novatech.es', 'sofia.navarro', Interaction.InteractionType.PROPOSAL, 'Envío de presupuesto sede Lisboa', 'Se envió propuesta detallada con descuento por volumen del 10%.', now - timedelta(days=4), Interaction.Outcome.PENDING, today + timedelta(days=5)),
            ('elena.vazquez@logisticaiberica.es', 'carlos.ruiz', Interaction.InteractionType.DEMO, 'Demostración panel de informes', 'Presentación en directo ante equipo directivo de Barcelona.', now - timedelta(days=62), Interaction.Outcome.POSITIVE, None),
            ('elena.vazquez@logisticaiberica.es', 'carlos.ruiz', Interaction.InteractionType.EMAIL, 'Confirmación de facturación Q2', 'Enviada documentación administrativa y calendario de formación.', now - timedelta(days=7), Interaction.Outcome.POSITIVE, today + timedelta(days=20)),
            ('a.ortega@logisticaiberica.es', 'carlos.ruiz', Interaction.InteractionType.CALL, 'Llamada de descubrimiento', 'Explicó necesidades de seguimiento de incidencias en rutas.', now - timedelta(days=18), Interaction.Outcome.PENDING, today + timedelta(days=3)),
            ('patricia.gil@saludintegral.es', 'diego.castro', Interaction.InteractionType.MEETING, 'Presentación presencial en Valencia', 'Muy interesados en centralizar el historial de pacientes B2B.', now - timedelta(days=35), Interaction.Outcome.POSITIVE, None),
            ('patricia.gil@saludintegral.es', 'diego.castro', Interaction.InteractionType.PROPOSAL, 'Propuesta económica definitiva', 'Enviada versión final revisada con plan de implantación.', now - timedelta(days=3), Interaction.Outcome.PENDING, today + timedelta(days=2)),
            ('roberto.iglesias@horizontefinanzas.es', 'carlos.ruiz', Interaction.InteractionType.MEETING, 'Comité de seguimiento estratégico', 'Evaluación muy positiva del ROI obtenido en el primer semestre.', now - timedelta(days=48), Interaction.Outcome.POSITIVE, None),
            ('roberto.iglesias@horizontefinanzas.es', 'carlos.ruiz', Interaction.InteractionType.CALL, 'Llamada de fidelización', 'Confirmado interés en renovar contrato por 2 años adicionales.', now - timedelta(days=2), Interaction.Outcome.POSITIVE, today + timedelta(days=10)),
            ('lucia.pena@horizontefinanzas.es', 'admin', Interaction.InteractionType.EMAIL, 'Respuesta a consulta web', 'Se envió dossier técnico y disponibilidad para videollamada.', now - timedelta(days=1), Interaction.Outcome.PENDING, today + timedelta(days=4)),
            ('miguel.herrera@mercadoverde.es', 'sofia.navarro', Interaction.InteractionType.CALL, 'Validación puesta en marcha', 'Equipo de tienda ya opera con el sistema sin incidencias.', now - timedelta(days=28), Interaction.Outcome.POSITIVE, None),
            ('carmen.ramos@mercadoverde.es', 'diego.castro', Interaction.InteractionType.EMAIL, 'Envío de caso de éxito retail', 'Compartimos resultados de implantaciones similares.', now - timedelta(days=9), Interaction.Outcome.NEUTRAL, today + timedelta(days=7)),
            ('david.molina@impulsodigital.es', 'diego.castro', Interaction.InteractionType.CALL, 'Primer contacto post-evento', 'Solicita demo rápida la próxima semana con su equipo.', now - timedelta(days=5), Interaction.Outcome.PENDING, today + timedelta(days=6)),
            ('nuria.blanco@impulsodigital.es', 'sofia.navarro', Interaction.InteractionType.DEMO, 'Demo personalizada para agencia', 'Gran interés en exportación a Excel y reportes por comercial.', now - timedelta(days=6), Interaction.Outcome.POSITIVE, today + timedelta(days=3)),
            ('fernando.suarez@consultoria-independiente.es', 'admin', Interaction.InteractionType.NOTE, 'Pausa temporal de proyecto', 'Nos indicó retomar conversaciones al inicio del tercer trimestre.', now - timedelta(days=42), Interaction.Outcome.NEGATIVE, None),
        ]

        created_interactions = 0
        for client_email, rep_username, itype, subject, summary, dt, outcome, follow_up in interactions_data:
            client = clients[client_email]
            _, created = Interaction.objects.get_or_create(
                client=client,
                subject=subject,
                defaults={
                    'user': users.get(rep_username),
                    'interaction_type': itype,
                    'summary': summary,
                    'date': dt,
                    'outcome': outcome,
                    'next_follow_up': follow_up,
                },
            )
            if created:
                created_interactions += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Datos cargados correctamente: {User.objects.count()} usuarios, '
                f'{Company.objects.count()} empresas, {Client.objects.count()} clientes, '
                f'{Interaction.objects.count()} interacciones ({created_interactions} nuevas).'
            )
        )
        self.stdout.write('Credenciales de acceso demo:')
        self.stdout.write('  - Admin:     usuario "admin"         / contraseña "Admin1234!"')
        self.stdout.write('  - Comercial: usuario "sofia.navarro" / contraseña "Demo1234!"')
        self.stdout.write('  - Gerente:   usuario "carlos.ruiz"   / contraseña "Demo1234!"')
