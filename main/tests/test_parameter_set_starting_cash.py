from django.test import TestCase

from main.forms import ParameterSetForm
from main.models import Session


class ParameterSetStartingCashTests(TestCase):
    fixtures = ["auth_user.json", "main.json"]

    def setUp(self):
        self.parameter_set = Session.objects.get(title="Sample").parameter_set

    def test_starting_cash_is_editable_and_serialized(self):
        form = ParameterSetForm()
        self.assertEqual(form.fields["starting_cash"].clean("250"), 250)

        parameters = self.parameter_set.json(update_required=True)
        self.assertEqual(parameters["starting_cash"], 100)
        parameters["starting_cash"] = 250

        self.assertEqual(self.parameter_set.from_dict(parameters)["status"], "success")
        self.parameter_set.refresh_from_db()
        self.assertEqual(self.parameter_set.starting_cash, 250)
        self.assertEqual(self.parameter_set.json()["starting_cash"], 250)
