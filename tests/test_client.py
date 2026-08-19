"""Checks for request encoding that must match ASP.NET AJAX."""

from datetime import date
import unittest
from urllib.parse import parse_qsl, urlencode

from bibliotheca_open_client import BibliothecaClient, Loan, RenewalStatus
from bibliotheca_open_client.client import FetchedPage


ACCOUNT_HTML = """
<form id="Form" action="/Mein-Konto">
<input type="hidden" name="__EVENTTARGET" value="">
<input type="submit" name="account$BtnExtendMediums" value="Renew selected">
<table id="dnn_ctr375_MainView_tpnlLoans_ucLoansView_grdViewLoans">
  <tr><th>Select</th><th>Cover</th><th>Title</th><th>Author</th>
      <th>Group</th><th>Due</th><th>Renewal</th></tr>
  <tr><td><div class="checkboxRegion">
    <input type="checkbox" name="row$chkSelect">
    <input type="hidden" name="row$CopyIdChx" value="copy-1">
  </div></td><td></td><td><a>Title</a></td><td></td><td></td>
  <td><span>Due:</span><span>20.08.2026</span></td><td></td></tr>
</table></form>
"""


class FakeResponse:
    status = 200
    url = "https://example.test/Mein-Konto"

    def raise_for_status(self) -> None:
        pass

    async def text(self) -> str:
        return ACCOUNT_HTML

    async def __aenter__(self) -> "FakeResponse":
        return self

    async def __aexit__(self, *_: object) -> None:
        pass


class FakeSession:
    def post(self, *_: object, **__: object) -> FakeResponse:
        return FakeResponse()


class VerificationClient(BibliothecaClient):
    def __init__(self) -> None:
        super().__init__("https://example.test", session=FakeSession())
        self.fetches = 0

    async def async_fetch_account_page(self, *, referer=None) -> FetchedPage:
        self.fetches += 1
        return FetchedPage("https://example.test/Mein-Konto", 200, ACCOUNT_HTML)

    async def async_fetch_loans(self, page=None) -> tuple[Loan, ...]:
        due_date = date(2026, 8, 20) if self.fetches == 1 else date(2026, 9, 16)
        return (
            Loan(
                "copy-1",
                "Title",
                None,
                None,
                due_date,
                RenewalStatus("copy-1", True, None, None),
            ),
        )


class LoginEncodingTest(unittest.TestCase):
    def test_utf8_urlencoding_round_trip(self) -> None:
        fields = (("username", "reader"), ("password", "päss&=+%"))
        body = urlencode(fields).encode("utf-8")

        self.assertEqual(fields, tuple(parse_qsl(body.decode("ascii"))))


class RenewalVerificationTest(unittest.IsolatedAsyncioTestCase):
    async def test_get_confirms_renewal_missing_from_post_response(self) -> None:
        result = await VerificationClient().async_renew_loan("copy-1")

        self.assertTrue(result.renewed)
        self.assertEqual(date(2026, 9, 16), result.new_due_date)


if __name__ == "__main__":
    unittest.main()
