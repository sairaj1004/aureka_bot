"""SYNTHETIC test site. All facts/numbers are invented for testing the pipeline; they are NOT AU Bank data."""
import threading, http.server, socketserver
from functools import partial

NAV = '<nav><a href="/">Home</a><a href="/x">Personal</a></nav><div class="menu">Login to NetBanking</div>'
FOOT = '<footer>Popular searches: savings account, fixed deposit, credit card. Copyright Demo Bank.</footer><div>Download the Demo app now for exclusive offers everywhere</div>'

PAGES = {
 "/personal-banking/savings-account": ("Demo Savings Account | Demo Bank", """<h1>Savings Account</h1>
<p>The Demo Savings Account offers interest up to 6.5% per annum on balances, credited quarterly.</p>
<h2>Minimum balance</h2><p>The average monthly balance required is Rs 5,000 in metro branches and Rs 2,000 in rural branches.</p>
<h2>Eligibility</h2><p>Resident Indian individuals above 18 years can open this account. Minors can open with a guardian.</p>
<h2>Documents required</h2><p>Aadhaar and PAN are needed for KYC along with one passport size photograph.</p>"""),
 "/personal-banking/fixed-deposit": ("Fixed Deposit | Demo Bank", """<h1>Fixed Deposit</h1>
<p>Open a Fixed Deposit for tenures from 7 days to 10 years. Senior citizens earn an extra 0.50% interest.</p>
<h2>Premature withdrawal</h2><p>Premature closure of a fixed deposit attracts a penalty of 1% on the applicable interest rate.</p>
<h2>Minimum deposit</h2><p>The minimum amount to open a fixed deposit is Rs 10,000.</p>"""),
 "/personal-banking/credit-card": ("Demo Credit Card | Demo Bank", """<h1>Credit Card</h1>
<p>The Demo Credit Card has an annual fee of Rs 499, waived on spends of Rs 1,50,000 in a year.</p>
<h2>Interest on dues</h2><p>Finance charges of 3.5% per month apply on unpaid dues after the due date.</p>
<h2>Reward points</h2><p>Earn 2 reward points for every Rs 100 spent on retail purchases.</p>"""),
 "/personal-banking/home-loan": ("Home Loan | Demo Bank", """<h1>Home Loan</h1>
<p>Home loan interest rates start from 8.75% per annum with tenure up to 30 years.</p>
<h2>Processing fee</h2><p>A processing fee of 0.5% of the loan amount applies, subject to a minimum of Rs 5,000.</p>
<h2>Eligibility</h2><p>Salaried and self employed applicants aged 21 to 65 years can apply for a home loan.</p>"""),
 "/personal-banking/debit-card": ("Debit Card | Demo Bank", """<h1>Debit Card</h1>
<p>The daily ATM withdrawal limit on the Demo Platinum Debit Card is Rs 1,00,000.</p>
<h2>How to block a debit card</h2><p>You can block your debit card from the Demo mobile app under Cards, then Block Card.</p>
<h2>Annual charges</h2><p>The annual maintenance charge for the Platinum Debit Card is Rs 250.</p>"""),
 "/personal-banking/nri-account": ("NRI Accounts | Demo Bank", """<h1>NRI Accounts</h1>
<p>Non resident Indians can open NRE, NRO and FCNR accounts. NRE account interest is tax free in India.</p>
<h2>Documents</h2><p>A valid passport, visa and overseas address proof are required for NRI account opening.</p>"""),
 "/support/contact-us": ("Contact Us | Demo Bank", """<h1>Contact Us</h1><p>Reach customer support through the mobile app chat or visit your nearest branch.</p>"""),
 "/support/contact-us/raise-complaint": ("Raise a Complaint | Demo Bank", """<h1>Raise a Complaint</h1><p>Submit your complaint online and track its status using the reference number.</p>"""),
 "/safe-banking/fraud-and-scam": ("Fraud and Scam | Demo Bank", """<h1>Fraud and Scam</h1><p>Never share your OTP, PIN or CVV. Report suspicious activity immediately through official channels.</p>"""),
 "/interest-rates/fixed-deposit-interest-rates": ("FD Interest Rates | Demo Bank", """<h1>Fixed Deposit Interest Rates</h1>
<p>The fixed deposit interest rate for 1 year to 2 years is 7.25% per annum for regular customers.</p>
<p>The interest rate for 5 years is 7.00% per annum for regular customers.</p>"""),
 "/personal-banking/upi": ("UPI Payments | Demo Bank", """<h1>UPI</h1><p>Send and receive money instantly with UPI. The per transaction UPI limit is Rs 1,00,000.</p>"""),
 "/personal-banking/locker": ("Safe Deposit Locker | Demo Bank", """<h1>Safe Deposit Locker</h1><p>Lockers are available in three sizes at select branches subject to availability. Annual rent depends on size and city.</p>"""),
 "/blogs/what-is-kyc": ("What is KYC | Demo Bank Blog", """<h1>What is KYC?</h1><p>KYC stands for Know Your Customer. It is the process banks use to verify the identity of customers.</p>"""),
 "/blogs/fd-vs-rd": ("FD vs RD | Demo Bank Blog", """<h1>FD vs RD</h1><p>A recurring deposit lets you save a fixed amount every month while a fixed deposit takes a lump sum.</p>"""),
 "/personal-banking/forex-card": ("Forex Card | Demo Bank", """<h1>Forex Card</h1><p>The Demo Forex Card can be loaded with multiple currencies and used abroad without cross currency markup on select currencies.</p>"""),
}

def page_html(title, body):
    return f"<html><head><title>{title}</title><script>var x=1;</script></head><body>{NAV}<main>{body}</main>{FOOT}</body></html>"

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in PAGES:
            et = '"v1"'
            if self.headers.get("If-None-Match") == et:
                self.send_response(304); self.end_headers(); return
            b = page_html(*PAGES[p]).encode()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("ETag", et)
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        else:
            self.send_response(404); self.end_headers()

def serve():
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
