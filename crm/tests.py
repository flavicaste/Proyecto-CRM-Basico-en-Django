from decimal import Decimal
from io import BytesIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .models import Client, Company, Interaction, User


class CRMBasicoTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='admin',
            password='Password123!',
            first_name='Karina',
            last_name='Perez',
            email='karina.perez@crmbasico.com.ar',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.rep1 = User.objects.create_user(
            username='sofia',
            password='Password123!',
            first_name='Sofía',
            last_name='Navarro',
            email='sofia@crmbasico.com.ar',
            role=User.Role.SALES,
        )
        self.rep2 = User.objects.create_user(
            username='carlos',
            password='Password123!',
            first_name='Carlos',
            last_name='Ruiz',
            email='carlos@crmbasico.com.ar',
            role=User.Role.MANAGER,
        )
        self.company_tech = Company.objects.create(
            name='Mercado Libre S.R.L.',
            industry=Company.Industry.TECH,
            tax_id='30-70308853-4',
            city='Buenos Aires',
            country='Argentina',
        )
        self.company_retail = Company.objects.create(
            name='Farmacity S.A.',
            industry=Company.Industry.RETAIL,
            tax_id='30-69213874-7',
            city='Buenos Aires',
            country='Argentina',
        )
        self.client1 = Client.objects.create(
            first_name='Martín',
            last_name='Serrano',
            email='martin@mercadolibre.com.ar',
            phone='+54 11 6510-1201',
            position='Gerente de Tecnología',
            company=self.company_tech,
            sales_rep=self.rep1,
            status=Client.Status.ACTIVE,
            estimated_value=Decimal('15000000.00'),
        )
        self.client2 = Client.objects.create(
            first_name='Camila',
            last_name='Ramos',
            email='camila@farmacity.com.ar',
            company=self.company_retail,
            sales_rep=self.rep2,
            status=Client.Status.NEGOTIATION,
            estimated_value=Decimal('9000000.00'),
        )
        self.interaction1 = Interaction.objects.create(
            client=self.client1,
            user=self.rep1,
            interaction_type=Interaction.InteractionType.CALL,
            subject='Llamada de seguimiento',
            summary='Confirmado interés en ampliar licencias en pesos argentinos.',
            date=timezone.now(),
            outcome=Interaction.Outcome.POSITIVE,
        )

    def test_authentication_required(self):
        response = self.client.get(reverse('crm:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('crm:login'), response.url)

    def test_dashboard_and_statistics_render_in_ars(self):
        self.client.force_login(self.admin_user)

        resp_dash = self.client.get(reverse('crm:dashboard'))
        self.assertEqual(resp_dash.status_code, 200)
        self.assertContains(resp_dash, 'Martín Serrano')
        self.assertContains(resp_dash, 'Karina Perez')
        self.assertContains(resp_dash, '$ ')
        self.assertNotContains(resp_dash, '€')

        resp_stats = self.client.get(reverse('crm:statistics'))
        self.assertEqual(resp_stats.status_code, 200)
        self.assertContains(resp_stats, 'Estadísticas comerciales')
        self.assertContains(resp_stats, '$ ARS')
        self.assertNotContains(resp_stats, '€')
        self.assertEqual(resp_stats.context['kpis']['total_clients'], 2)
        self.assertEqual(resp_stats.context['kpis']['active_clients'], 1)
        self.assertEqual(resp_stats.context['kpis']['conversion_rate'], 50.0)

    def test_client_search_by_name_email_and_company(self):
        self.client.force_login(self.rep1)
        url = reverse('crm:client_list')

        # Por nombre completo
        r_name = self.client.get(url, {'q': 'Martín Serrano'})
        self.assertContains(r_name, 'Martín Serrano')
        self.assertNotContains(r_name, 'Camila Ramos')

        # Por email
        r_email = self.client.get(url, {'q': 'camila@farmacity.com.ar'})
        self.assertContains(r_email, 'Camila Ramos')
        self.assertNotContains(r_email, 'Martín Serrano')

        # Por empresa
        r_company = self.client.get(url, {'q': 'Mercado Libre'})
        self.assertContains(r_company, 'Martín Serrano')
        self.assertNotContains(r_company, 'Camila Ramos')

    def test_sales_rep_relationship_and_mine_filter(self):
        self.client.force_login(self.rep1)
        r_mine = self.client.get(reverse('crm:client_list'), {'mine': '1'})
        self.assertContains(r_mine, 'Martín Serrano')
        self.assertNotContains(r_mine, 'Camila Ramos')

        r_reps = self.client.get(reverse('crm:sales_rep_list'))
        self.assertEqual(r_reps.status_code, 200)
        self.assertContains(r_reps, 'Karina Perez')
        self.assertContains(r_reps, 'Sofía Navarro')

        r_rep_detail = self.client.get(reverse('crm:sales_rep_detail', args=[self.rep2.pk]))
        self.assertEqual(r_rep_detail.status_code, 200)
        self.assertContains(r_rep_detail, 'Camila Ramos')

    def test_client_crud(self):
        self.client.force_login(self.rep1)

        # Create
        create_resp = self.client.post(reverse('crm:client_create'), {
            'first_name': 'Agustina',
            'last_name': 'Vázquez',
            'email': 'agustina@mercadolibre.com.ar',
            'phone': '+54 11 5555-8888',
            'position': 'Gerenta de Compras',
            'company': self.company_tech.pk,
            'sales_rep': self.rep1.pk,
            'status': Client.Status.PROSPECT,
            'estimated_value': '12500000.00',
            'notes': 'Contacto clave en Buenos Aires.',
        })
        self.assertEqual(create_resp.status_code, 302)
        created = Client.objects.get(email='agustina@mercadolibre.com.ar')
        self.assertEqual(created.sales_rep, self.rep1)

        # Update
        update_resp = self.client.post(reverse('crm:client_update', args=[created.pk]), {
            'first_name': 'Agustina',
            'last_name': 'Vázquez',
            'email': 'agustina@mercadolibre.com.ar',
            'phone': '+54 11 5555-8888',
            'position': 'Directora de Compras',
            'company': self.company_tech.pk,
            'sales_rep': self.rep2.pk,
            'status': Client.Status.ACTIVE,
            'estimated_value': '18000000.00',
            'notes': 'Reasignada a Carlos.',
        })
        self.assertEqual(update_resp.status_code, 302)
        created.refresh_from_db()
        self.assertEqual(created.sales_rep, self.rep2)
        self.assertEqual(created.status, Client.Status.ACTIVE)

        # Delete
        delete_resp = self.client.post(reverse('crm:client_delete', args=[created.pk]))
        self.assertEqual(delete_resp.status_code, 302)
        self.assertFalse(Client.objects.filter(pk=created.pk).exists())

    def test_interaction_crud_and_quick_add(self):
        self.client.force_login(self.rep1)

        # Quick add from client detail
        dt_str = timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M')
        quick_resp = self.client.post(reverse('crm:client_detail', args=[self.client1.pk]), {
            'interaction_type': Interaction.InteractionType.MEETING,
            'subject': 'Reunión técnica',
            'date': dt_str,
            'outcome': Interaction.Outcome.POSITIVE,
            'summary': 'Revisión de requisitos de integración.',
        })
        self.assertEqual(quick_resp.status_code, 302)
        interaction = Interaction.objects.get(subject='Reunión técnica')
        self.assertEqual(interaction.client, self.client1)
        self.assertEqual(interaction.user, self.rep1)

        # Update
        upd_resp = self.client.post(reverse('crm:interaction_update', args=[interaction.pk]), {
            'client': self.client1.pk,
            'user': self.rep1.pk,
            'interaction_type': Interaction.InteractionType.PROPOSAL,
            'subject': 'Propuesta enviada',
            'date': dt_str,
            'outcome': Interaction.Outcome.PENDING,
            'summary': 'Presupuesto en $ ARS enviado por email.',
        })
        self.assertEqual(upd_resp.status_code, 302)
        interaction.refresh_from_db()
        self.assertEqual(interaction.subject, 'Propuesta enviada')

        # Delete
        del_resp = self.client.post(reverse('crm:interaction_delete', args=[interaction.pk]))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Interaction.objects.filter(pk=interaction.pk).exists())

    def test_company_crud(self):
        self.client.force_login(self.rep1)
        create_resp = self.client.post(reverse('crm:company_create'), {
            'name': 'Despegar.com.ar S.A.',
            'industry': Company.Industry.TECH,
            'tax_id': '30-70130711-5',
            'city': 'Buenos Aires',
            'country': 'Argentina',
        })
        self.assertEqual(create_resp.status_code, 302)
        company = Company.objects.get(name='Despegar.com.ar S.A.')

        detail_resp = self.client.get(reverse('crm:company_detail', args=[company.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Despegar.com.ar S.A.')
        self.assertContains(detail_resp, 'CUIT: 30-70130711-5')

        delete_resp = self.client.post(reverse('crm:company_delete', args=[company.pk]))
        self.assertEqual(delete_resp.status_code, 302)
        self.assertFalse(Company.objects.filter(pk=company.pk).exists())

    def test_exports_csv_and_excel(self):
        self.client.force_login(self.rep1)

        # Clientes CSV filtrado
        csv_resp = self.client.get(reverse('crm:export_clients_csv'), {'q': 'Mercado Libre'})
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('text/csv', csv_resp['Content-Type'])
        content = csv_resp.content.decode('utf-8-sig')
        self.assertIn('Valor estimado ($ ARS)', content)
        self.assertIn('martin@mercadolibre.com.ar', content)
        self.assertNotIn('camila@farmacity.com.ar', content)

        # Clientes Excel completo
        xlsx_resp = self.client.get(reverse('crm:export_clients_excel'))
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn('spreadsheetml', xlsx_resp['Content-Type'])
        wb = load_workbook(BytesIO(xlsx_resp.content))
        ws = wb.active
        self.assertEqual(ws.title, 'Clientes')
        self.assertEqual(ws.cell(row=1, column=2).value, 'Nombre completo')
        self.assertEqual(ws.cell(row=1, column=9).value, 'Valor estimado ($ ARS)')
        self.assertIn('$', ws.cell(row=2, column=9).number_format)
        # 1 header + 2 clients + 1 total row = 4 rows
        self.assertEqual(ws.max_row, 4)

        # Interacciones CSV y Excel
        int_csv = self.client.get(reverse('crm:export_interactions_csv'))
        self.assertEqual(int_csv.status_code, 200)
        self.assertIn('Llamada de seguimiento', int_csv.content.decode('utf-8-sig'))

        int_xlsx = self.client.get(reverse('crm:export_interactions_excel'))
        self.assertEqual(int_xlsx.status_code, 200)
        wb_int = load_workbook(BytesIO(int_xlsx.content))
        self.assertEqual(wb_int.active.title, 'Interacciones')
        self.assertEqual(wb_int.active.max_row, 2)

    def test_seed_crm_loads_argentinian_companies_and_karina_perez(self):
        call_command('seed_crm', '--reset')
        admin = User.objects.get(username='admin')
        self.assertEqual(admin.display_name, 'Karina Perez')
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertGreaterEqual(Company.objects.filter(country='Argentina').count(), 8)
        self.assertTrue(Company.objects.filter(name='Mercado Libre S.R.L.').exists())
        self.assertTrue(Company.objects.filter(name='YPF S.A.').exists())
