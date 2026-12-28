from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from crm.models import Client, Company, Interaction, User


class Command(BaseCommand):
    help = 'Carga datos iniciales realistas de empresas argentinas en pesos argentinos ($ ARS) para el CRM Básico.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--if-empty',
            action='store_true',
            help='Solo inserta datos si todavía no existen clientes en la base de datos.',
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Elimina los datos existentes de usuarios, empresas, clientes e interacciones antes de cargar el seed.',
        )

    def handle(self, *args, **options):
        if options['reset']:
            Interaction.objects.all().delete()
            Client.objects.all().delete()
            Company.objects.all().delete()
            User.objects.all().delete()
            self.stdout.write(self.style.WARNING('Datos previos eliminados (--reset).'))

        if options['if_empty'] and Client.objects.exists():
            self.stdout.write(self.style.WARNING('La base de datos ya contiene datos. Se omite seed_crm.'))
            return

        # 1. Comerciales / Usuarios
        users_data = [
            {
                'username': 'admin',
                'first_name': 'Karina',
                'last_name': 'Perez',
                'email': 'karina.perez@crmbasico.com.ar',
                'role': User.Role.ADMIN,
                'department': 'Dirección Comercial',
                'job_title': 'Administradora Comercial',
                'phone': '+54 11 5234-1001',
                'is_staff': True,
                'is_superuser': True,
                'password': 'Admin1234!',
            },
            {
                'username': 'carlos.ruiz',
                'first_name': 'Carlos',
                'last_name': 'Ruiz',
                'email': 'carlos.ruiz@crmbasico.com.ar',
                'role': User.Role.MANAGER,
                'department': 'Ventas B2B',
                'job_title': 'Gerente de Cuentas',
                'phone': '+54 11 5234-1002',
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo1234!',
            },
            {
                'username': 'sofia.navarro',
                'first_name': 'Sofía',
                'last_name': 'Navarro',
                'email': 'sofia.navarro@crmbasico.com.ar',
                'role': User.Role.SALES,
                'department': 'Ventas B2B',
                'job_title': 'Ejecutiva Comercial Senior',
                'phone': '+54 11 5234-1003',
                'is_staff': False,
                'is_superuser': False,
                'password': 'Demo1234!',
            },
            {
                'username': 'diego.castro',
                'first_name': 'Diego',
                'last_name': 'Castro',
                'email': 'diego.castro@crmbasico.com.ar',
                'role': User.Role.SALES,
                'department': 'Expansión Interior',
                'job_title': 'Ejecutivo Comercial',
                'phone': '+54 351 489-2040',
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

        # 2. Empresas argentinas
        companies_data = [
            {
                'name': 'Mercado Libre S.R.L.',
                'industry': Company.Industry.TECH,
                'tax_id': '30-70308853-4',
                'email': 'empresas@mercadolibre.com.ar',
                'phone': '+54 11 4640-8000',
                'website': 'https://www.mercadolibre.com.ar',
                'address': 'Av. Caseros 3039, Parque Patricios',
                'city': 'Buenos Aires',
                'country': 'Argentina',
                'notes': 'Compañía líder de comercio electrónico y servicios fintech en Latinoamérica.',
            },
            {
                'name': 'Globant S.A.',
                'industry': Company.Industry.TECH,
                'tax_id': '30-70845231-9',
                'email': 'contacto@globant.com.ar',
                'phone': '+54 11 4109-1700',
                'website': 'https://www.globant.com',
                'address': 'Ing. Butty 240, Retiro',
                'city': 'Buenos Aires',
                'country': 'Argentina',
                'notes': 'Empresa argentina de ingeniería de software y transformación digital.',
            },
            {
                'name': 'Grupo Arcor S.A.I.C.',
                'industry': Company.Industry.INDUSTRY,
                'tax_id': '30-50279317-5',
                'email': 'comercial@arcor.com.ar',
                'phone': '+54 351 420-8200',
                'website': 'https://www.arcor.com',
                'address': 'Av. Fulvio Salvador Pagani 487',
                'city': 'Córdoba',
                'country': 'Argentina',
                'notes': 'Grupo industrial argentino líder en alimentos, agronegocios y packaging.',
            },
            {
                'name': 'YPF S.A.',
                'industry': Company.Industry.INDUSTRY,
                'tax_id': '30-54668997-9',
                'email': 'proveedores@ypf.com.ar',
                'phone': '+54 11 5441-2000',
                'website': 'https://www.ypf.com',
                'address': 'Macacha Güemes 515, Puerto Madero',
                'city': 'Buenos Aires',
                'country': 'Argentina',
                'notes': 'Principal empresa energética integrada de la República Argentina.',
            },
            {
                'name': 'Banco Galicia S.A.U.',
                'industry': Company.Industry.FINANCE,
                'tax_id': '30-50000173-5',
                'email': 'bancaempresas@galicia.com.ar',
                'phone': '+54 11 6329-0000',
                'website': 'https://www.galicia.ar',
                'address': 'Tte. Gral. Juan Domingo Perón 407',
                'city': 'Buenos Aires',
                'country': 'Argentina',
                'notes': 'Entidad financiera privada líder en banca corporativa y soluciones digitales.',
            },
            {
                'name': 'OSDE',
                'industry': Company.Industry.HEALTH,
                'tax_id': '30-54674125-3',
                'email': 'corporativo@osde.com.ar',
                'phone': '+54 341 440-9000',
                'website': 'https://www.osde.com.ar',
                'address': 'Bv. Oroño 949',
                'city': 'Rosario',
                'country': 'Argentina',
                'notes': 'Red de servicios médicos asistenciales con cobertura en todo el país.',
            },
            {
                'name': 'Andreani Logística S.A.',
                'industry': Company.Industry.INDUSTRY,
                'tax_id': '30-69801114-5',
                'email': 'ventas@andreani.com.ar',
                'phone': '+54 11 4505-5500',
                'website': 'https://www.andreani.com',
                'address': 'Av. Santo Domingo 3220, Parque Industrial Norlog',
                'city': 'Tigre, Buenos Aires',
                'country': 'Argentina',
                'notes': 'Operador logístico nacional especializado en distribución y e-commerce.',
            },
            {
                'name': 'Farmacity S.A.',
                'industry': Company.Industry.RETAIL,
                'tax_id': '30-69213874-7',
                'email': 'compras@farmacity.com.ar',
                'phone': '+54 11 4320-1200',
                'website': 'https://www.farmacity.com',
                'address': 'Av. Santa Fe 2450, Recoleta',
                'city': 'Buenos Aires',
                'country': 'Argentina',
                'notes': 'Cadena argentina de retail farmacéutico y bienestar en expansión federal.',
            },
        ]

        companies = {}
        for cdata in companies_data:
            company, _ = Company.objects.get_or_create(name=cdata['name'], defaults=cdata)
            companies[company.name] = company

        # 3. Clientes (valores estimados en pesos argentinos $ ARS)
        clients_data = [
            ('Martín', 'Serrano', 'martin.serrano@mercadolibre.com.ar', '+54 11 6510-1201', 'Gerente de Tecnología', 'Mercado Libre S.R.L.', 'sofia.navarro', Client.Status.ACTIVE, Decimal('28500000.00'), 'Contrato anual de licencias y soporte corporativo para equipos de CABA.'),
            ('Julieta', 'Domínguez', 'j.dominguez@mercadolibre.com.ar', '+54 11 6510-1202', 'Líder de Operaciones', 'Mercado Libre S.R.L.', 'sofia.navarro', Client.Status.NEGOTIATION, Decimal('16400000.00'), 'Evaluando módulo adicional para el centro de distribución de Mercado Central.'),
            ('Nicolás', 'Fernández', 'n.fernandez@globant.com.ar', '+54 11 6511-2301', 'Director de Alianzas', 'Globant S.A.', 'carlos.ruiz', Client.Status.ACTIVE, Decimal('22000000.00'), 'Cuenta estratégica con proyectos activos en Buenos Aires y Tandil.'),
            ('Agustina', 'Vázquez', 'agustina.vazquez@arcor.com.ar', '+54 351 520-3010', 'Gerenta de Compras', 'Grupo Arcor S.A.I.C.', 'carlos.ruiz', Client.Status.ACTIVE, Decimal('35000000.00'), 'Implementación para plantas productivas de Córdoba y Arroyito.'),
            ('Federico', 'Ortega', 'f.ortega@arcor.com.ar', '+54 351 520-3011', 'Jefe de Logística', 'Grupo Arcor S.A.I.C.', 'diego.castro', Client.Status.PROSPECT, Decimal('11200000.00'), 'Interesado en reportes automatizados de distribución regional.'),
            ('Santiago', 'Gómez', 'santiago.gomez@ypf.com.ar', '+54 11 6522-4010', 'Gerente de Sistemas', 'YPF S.A.', 'admin', Client.Status.NEGOTIATION, Decimal('42000000.00'), 'Propuesta económica presentada por Karina Perez; pendiente de comité de compras.'),
            ('Roberto', 'Iglesias', 'roberto.iglesias@galicia.com.ar', '+54 11 6534-0501', 'Director de Banca Empresas', 'Banco Galicia S.A.U.', 'carlos.ruiz', Client.Status.ACTIVE, Decimal('38500000.00'), 'Renovación anual prevista para el próximo trimestre.'),
            ('Lucía', 'Peña', 'lucia.pena@galicia.com.ar', '+54 11 6534-0502', 'Responsable de Cumplimiento', 'Banco Galicia S.A.U.', 'admin', Client.Status.LEAD, Decimal('12800000.00'), 'Solicitó información técnica y presupuesto en pesos a través del sitio web.'),
            ('Patricia', 'Gil', 'patricia.gil@osde.com.ar', '+54 341 530-3401', 'Gerenta Regional Litoral', 'OSDE', 'diego.castro', Client.Status.NEGOTIATION, Decimal('19500000.00'), 'Evaluando centralización de cuentas corporativas en Rosario y Santa Fe.'),
            ('Matías', 'Herrera', 'matias.herrera@andreani.com.ar', '+54 11 6545-0601', 'Director Comercial', 'Andreani Logística S.A.', 'sofia.navarro', Client.Status.ACTIVE, Decimal('24800000.00'), 'Muy satisfecho con la puesta en marcha en la planta Norlog.'),
            ('Camila', 'Ramos', 'camila.ramos@farmacity.com.ar', '+54 11 6556-0701', 'Responsable de Expansión', 'Farmacity S.A.', 'diego.castro', Client.Status.PROSPECT, Decimal('14600000.00'), 'Planifica sumar nuevas sucursales de Mendoza y Salta al CRM.'),
            ('Esteban', 'Suárez', 'esteban.suarez@consultoria-ba.com.ar', '+54 11 6567-0801', 'Consultor Independiente', None, 'admin', Client.Status.INACTIVE, Decimal('4200000.00'), 'Proyecto pausado temporalmente hasta el próximo semestre.'),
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
            ('martin.serrano@mercadolibre.com.ar', 'sofia.navarro', Interaction.InteractionType.MEETING, 'Reunión de cierre anual en Parque Patricios', 'Se revisaron métricas de adopción y se acordó ampliar 20 licencias en pesos argentinos.', now - timedelta(days=95), Interaction.Outcome.POSITIVE, None),
            ('martin.serrano@mercadolibre.com.ar', 'sofia.navarro', Interaction.InteractionType.CALL, 'Seguimiento trimestral de plataforma', 'Operación estable; consultan por integración vía API con su sistema interno.', now - timedelta(days=12), Interaction.Outcome.POSITIVE, today + timedelta(days=14)),
            ('j.dominguez@mercadolibre.com.ar', 'sofia.navarro', Interaction.InteractionType.PROPOSAL, 'Envío de presupuesto Centro de Distribución', 'Se envió propuesta detallada en $ ARS con bonificación por volumen del 10%.', now - timedelta(days=4), Interaction.Outcome.PENDING, today + timedelta(days=5)),
            ('n.fernandez@globant.com.ar', 'carlos.ruiz', Interaction.InteractionType.DEMO, 'Demostración de reportes ejecutivos', 'Presentación en directo ante el equipo de alianzas en Retiro.', now - timedelta(days=55), Interaction.Outcome.POSITIVE, None),
            ('agustina.vazquez@arcor.com.ar', 'carlos.ruiz', Interaction.InteractionType.DEMO, 'Demostración panel de informes en Córdoba', 'Presentación comercial para el equipo de compras de Grupo Arcor.', now - timedelta(days=62), Interaction.Outcome.POSITIVE, None),
            ('agustina.vazquez@arcor.com.ar', 'carlos.ruiz', Interaction.InteractionType.EMAIL, 'Confirmación de facturación trimestral', 'Enviada documentación administrativa, CUIT y calendario de capacitación.', now - timedelta(days=7), Interaction.Outcome.POSITIVE, today + timedelta(days=20)),
            ('f.ortega@arcor.com.ar', 'diego.castro', Interaction.InteractionType.CALL, 'Llamada de relevamiento logístico', 'Detalló necesidades de seguimiento de incidencias en rutas del interior.', now - timedelta(days=18), Interaction.Outcome.PENDING, today + timedelta(days=3)),
            ('santiago.gomez@ypf.com.ar', 'admin', Interaction.InteractionType.MEETING, 'Reunión ejecutiva en Puerto Madero', 'Karina Perez presentó el plan de implementación y soporte local para YPF.', now - timedelta(days=14), Interaction.Outcome.POSITIVE, None),
            ('santiago.gomez@ypf.com.ar', 'admin', Interaction.InteractionType.PROPOSAL, 'Propuesta comercial definitiva en $ ARS', 'Enviada propuesta final revisada con cronograma de despliegue.', now - timedelta(days=2), Interaction.Outcome.PENDING, today + timedelta(days=3)),
            ('roberto.iglesias@galicia.com.ar', 'carlos.ruiz', Interaction.InteractionType.MEETING, 'Comité de seguimiento estratégico', 'Evaluación muy positiva del retorno obtenido en el primer semestre.', now - timedelta(days=48), Interaction.Outcome.POSITIVE, None),
            ('roberto.iglesias@galicia.com.ar', 'carlos.ruiz', Interaction.InteractionType.CALL, 'Llamada de fidelización y renovación', 'Confirmado interés en renovar el acuerdo comercial por 2 años adicionales.', now - timedelta(days=3), Interaction.Outcome.POSITIVE, today + timedelta(days=10)),
            ('lucia.pena@galicia.com.ar', 'admin', Interaction.InteractionType.EMAIL, 'Respuesta a consulta web corporativa', 'Se envió dossier técnico y disponibilidad para videollamada con Karina Perez.', now - timedelta(days=1), Interaction.Outcome.PENDING, today + timedelta(days=4)),
            ('patricia.gil@osde.com.ar', 'diego.castro', Interaction.InteractionType.MEETING, 'Presentación presencial en Rosario', 'Muy interesados en centralizar el historial de cuentas empresariales.', now - timedelta(days=35), Interaction.Outcome.POSITIVE, None),
            ('patricia.gil@osde.com.ar', 'diego.castro', Interaction.InteractionType.PROPOSAL, 'Envío de cotización regional Litoral', 'Presupuesto en pesos argentinos enviado para revisión de gerencia.', now - timedelta(days=5), Interaction.Outcome.PENDING, today + timedelta(days=2)),
            ('matias.herrera@andreani.com.ar', 'sofia.navarro', Interaction.InteractionType.CALL, 'Validación puesta en marcha Norlog', 'Equipo comercial de Andreani ya opera con el CRM sin inconvenientes.', now - timedelta(days=28), Interaction.Outcome.POSITIVE, None),
            ('camila.ramos@farmacity.com.ar', 'diego.castro', Interaction.InteractionType.EMAIL, 'Envío de caso de éxito retail argentino', 'Compartimos métricas de implementación en cadenas con múltiples sucursales.', now - timedelta(days=9), Interaction.Outcome.NEUTRAL, today + timedelta(days=7)),
            ('esteban.suarez@consultoria-ba.com.ar', 'admin', Interaction.InteractionType.NOTE, 'Pausa temporal de proyecto', 'Indicó retomar conversaciones en el próximo trimestre.', now - timedelta(days=42), Interaction.Outcome.NEGATIVE, None),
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
                f'{Company.objects.count()} empresas argentinas, {Client.objects.count()} clientes, '
                f'{Interaction.objects.count()} interacciones ({created_interactions} nuevas).'
            )
        )
        self.stdout.write('Credenciales de acceso demo:')
        self.stdout.write('  - Admin (Karina Perez): usuario "admin"         / contraseña "Admin1234!"')
        self.stdout.write('  - Comercial:            usuario "sofia.navarro" / contraseña "Demo1234!"')
        self.stdout.write('  - Gerente:              usuario "carlos.ruiz"   / contraseña "Demo1234!"')
