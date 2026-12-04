from django.test import TestCase
from django.urls import reverse


class HomePlaceholderTests(TestCase):
    def test_homepage_renders_with_bootstrap(self):
        response = self.client.get(reverse('events:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'EventEase')
        self.assertContains(response, 'bootstrap@5.3.3')
