from decimal import Decimal
from io import BytesIO

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .models import Client, Company, Interaction, User


class CRMBasicoTests(TestCase):
    def setUp(self):
        self.rep1 = User.objects.create_user(
            username='sofia',
            password='Password123!',
            first_name='Sofía',
            last_name='Navarro',
            email='sofia@crm.test',
            role=User.Role.SALES,
        )
        self.rep2 = User.objects.create_user(
            username='carlos',
            password='Password123!',
            first_name='Carlos',
            last_name='Ruiz',
            email='carlos@crm.test',
            role=User.Role.MANAGER,
        )
        self.company_tech = Company.objects.create(
            name='NovaTech Solutions',
            industry=Company.Industry.TECH,
            city='Madrid',
        )
        self.company_retail = Company.objects.create(
            name='Mercado Verde',
            industry=Company.Industry.RETAIL,
            city='Sevilla',
        )
        self.client1 = Client.objects.create(
            first_name='Marta',
            last_name='Serrano',
            email='marta@novatech.es',
            phone='+34 600 111 222',
            position='CTO',
            company=self.company_tech,
            sales_rep=self.rep1,
            status=Client.Status.ACTIVE,
            estimated_value=Decimal('15000.00'),
        )
        self.client2 = Client.objects.create(
            first_name='Miguel',
            last_name='Herrera',
            email='miguel@mercadoverde.es',
            company=self.company_retail,
            sales_rep=self.rep2,
            status=Client.Status.NEGOTIATION,
            estimated_value=Decimal('9000.00'),
        )
        self.interaction1 = Interaction.objects.create(
            client=self.client1,
            user=self.rep1,
            interaction_type=Interaction.InteractionType.CALL,
            subject='Llamada de seguimiento',
            summary='Confirmado interés en ampliar licencias.',
            date=timezone.now(),
            outcome=Interaction.Outcome.POSITIVE,
        )

    def test_authentication_required(self):
        response = self.client.get(reverse('crm:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('crm:login'), response.url)

    def test_dashboard_and_statistics_render(self):
        self.client.force_login(self.rep1)

        resp_dash = self.client.get(reverse('crm:dashboard'))
        self.assertEqual(resp_dash.status_code, 200)
        self.assertContains(resp_dash, 'Marta Serrano')

        resp_stats = self.client.get(reverse('crm:statistics'))
        self.assertEqual(resp_stats.status_code, 200)
        self.assertContains(resp_stats, 'Estadísticas comerciales')
        self.assertEqual(resp_stats.context['kpis']['total_clients'], 2)
        self.assertEqual(resp_stats.context['kpis']['active_clients'], 1)
        self.assertEqual(resp_stats.context['kpis']['conversion_rate'], 50.0)

    def test_client_search_by_name_email_and_company(self):
        self.client.force_login(self.rep1)
        url = reverse('crm:client_list')

        # Por nombre completo
        r_name = self.client.get(url, {'q': 'Marta Serrano'})
        self.assertContains(r_name, 'Marta Serrano')
        self.assertNotContains(r_name, 'Miguel Herrera')

        # Por email
        r_email = self.client.get(url, {'q': 'miguel@mercadoverde.es'})
        self.assertContains(r_email, 'Miguel Herrera')
        self.assertNotContains(r_email, 'Marta Serrano')

        # Por empresa
        r_company = self.client.get(url, {'q': 'NovaTech'})
        self.assertContains(r_company, 'Marta Serrano')
        self.assertNotContains(r_company, 'Miguel Herrera')

    def test_sales_rep_relationship_and_mine_filter(self):
        self.client.force_login(self.rep1)
        r_mine = self.client.get(reverse('crm:client_list'), {'mine': '1'})
        self.assertContains(r_mine, 'Marta Serrano')
        self.assertNotContains(r_mine, 'Miguel Herrera')

        r_reps = self.client.get(reverse('crm:sales_rep_list'))
        self.assertEqual(r_reps.status_code, 200)
        self.assertContains(r_reps, 'Sofía Navarro')

        r_rep_detail = self.client.get(reverse('crm:sales_rep_detail', args=[self.rep2.pk]))
        self.assertEqual(r_rep_detail.status_code, 200)
        self.assertContains(r_rep_detail, 'Miguel Herrera')

    def test_client_crud(self):
        self.client.force_login(self.rep1)

        # Create
        create_resp = self.client.post(reverse('crm:client_create'), {
            'first_name': 'Elena',
            'last_name': 'Vázquez',
            'email': 'elena@novatech.es',
            'phone': '+34 611 999 888',
            'position': 'Directora de Compras',
            'company': self.company_tech.pk,
            'sales_rep': self.rep1.pk,
            'status': Client.Status.PROSPECT,
            'estimated_value': '12500.00',
            'notes': 'Contacto clave.',
        })
        self.assertEqual(create_resp.status_code, 302)
        created = Client.objects.get(email='elena@novatech.es')
        self.assertEqual(created.sales_rep, self.rep1)

        # Update
        update_resp = self.client.post(reverse('crm:client_update', args=[created.pk]), {
            'first_name': 'Elena',
            'last_name': 'Vázquez',
            'email': 'elena@novatech.es',
            'phone': '+34 611 999 888',
            'position': 'VP Compras',
            'company': self.company_tech.pk,
            'sales_rep': self.rep2.pk,
            'status': Client.Status.ACTIVE,
            'estimated_value': '18000.00',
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
            'summary': 'Presupuesto enviado por email.',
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
            'name': 'Impulso Digital',
            'industry': Company.Industry.MARKETING,
            'city': 'Bilbao',
            'country': 'España',
        })
        self.assertEqual(create_resp.status_code, 302)
        company = Company.objects.get(name='Impulso Digital')

        detail_resp = self.client.get(reverse('crm:company_detail', args=[company.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Impulso Digital')

        delete_resp = self.client.post(reverse('crm:company_delete', args=[company.pk]))
        self.assertEqual(delete_resp.status_code, 302)
        self.assertFalse(Company.objects.filter(pk=company.pk).exists())

    def test_exports_csv_and_excel(self):
        self.client.force_login(self.rep1)

        # Clientes CSV filtrado
        csv_resp = self.client.get(reverse('crm:export_clients_csv'), {'q': 'NovaTech'})
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('text/csv', csv_resp['Content-Type'])
        content = csv_resp.content.decode('utf-8-sig')
        self.assertIn('marta@novatech.es', content)
        self.assertNotIn('miguel@mercadoverde.es', content)

        # Clientes Excel completo
        xlsx_resp = self.client.get(reverse('crm:export_clients_excel'))
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn('spreadsheetml', xlsx_resp['Content-Type'])
        wb = load_workbook(BytesIO(xlsx_resp.content))
        ws = wb.active
        self.assertEqual(ws.title, 'Clientes')
        self.assertEqual(ws.cell(row=1, column=2).value, 'Nombre completo')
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
