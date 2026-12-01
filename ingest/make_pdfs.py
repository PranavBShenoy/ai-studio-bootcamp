from pathlib import Path
from fpdf import FPDF

Path("docs").mkdir(exist_ok=True)


class ManualPDF(FPDF):
    def __init__(self, title: str):
        super().__init__()
        self.doc_title = title
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.cell(0, 8, self.doc_title, ln=True, align="R")
        self.ln(2)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 8, f"Page {self.page_no()}", align="C")

    def section(self, heading: str, body: str):
        self.set_font("Helvetica", "B", 12)
        self.ln(4)
        self.cell(0, 8, heading, ln=True)
        self.set_font("Helvetica", "", 10)
        self.multi_cell(0, 5.5, body)
        self.ln(2)

    def simple_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int]):
        self.ln(2)
        self.set_font("Helvetica", "B", 9)
        for w, h in zip(col_widths, headers):
            self.cell(w, 7, h, border=1)
        self.ln()
        self.set_font("Helvetica", "", 9)
        for row in rows:
            for w, val in zip(col_widths, row):
                self.cell(w, 7, val, border=1)
            self.ln()
        self.ln(3)


# PDF 1: Warranty & RMA Policy
p1 = ManualPDF("Shenoy Computers - Warranty & RMA Policy Manual")
p1.add_page()
p1.section(
    "1. Standard Warranty & DOA Rules",
    "Standard OEM warranty covers manufacturing and hardware component defects for 12 months from invoice date unless extended. Dead on Arrival (DOA) units reported within 7 calendar days of delivery qualify for direct replacement once verified with serial number and fault notes.",
)
p1.simple_table(
    ["Case Type", "Window", "Resolution SLA", "Required Proof"],
    [
        ["DOA Unit", "Within 7 days", "3-4 business days", "Invoice + Serial + Fault log"],
        ["Standard RMA", "Within warranty", "5-7 business days", "Serial + RMA slip"],
        ["Out of Warranty", "Post-warranty", "Paid estimate first", "Approval sign-off"],
    ],
    [40, 35, 45, 70],
)
p1.add_page()
p1.section(
    "2. Exclusions & Accidental Damage",
    "Standard warranty does not cover liquid spills, burn marks, physical drops, unauthorized BIOS/firmware tampering, or surge damage from ungrounded power sockets. Accidental Damage Protection (ADP) applies only if active on the device serial at the time of incident.",
)
p1.output("docs/warranty_rma_policy.pdf")

# PDF 2: B2B Billing & Credit SOP
p2 = ManualPDF("Shenoy Computers - B2B Billing & Dealer Credit SOP")
p2.add_page()
p2.section(
    "1. GST Invoicing & Payment Terms",
    "All B2B tax invoices require a valid 15-character GSTIN and billing address verified prior to dispatch. Accepted payment modes are UPI, NEFT/RTGS, corporate cards, and approved dealer credit terms.",
)
p2.simple_table(
    ["Dealer Tier", "Credit Limit", "Settlement Cycle", "Late Fee"],
    [
        ["Tier A Partner", "Up to Rs 5,00,000", "Net 30 days", "1.5% per month"],
        ["Tier B Reseller", "Up to Rs 1,50,000", "Net 15 days", "1.5% per month"],
        ["New Account", "Advance / Proforma", "Immediate", "N/A"],
    ],
    [45, 45, 45, 55],
)
p2.add_page()
p2.section(
    "2. Refund & Credit Note Handling",
    "Approved order cancellations or return credit notes are issued after physical stock inspection at the warehouse. Bank and UPI refunds typically settle within 3 to 5 working days.",
)
p2.output("docs/b2b_billing_credit_policy.pdf")

# PDF 3: Network & CCTV Troubleshooting Guide
p3 = ManualPDF("Shenoy Computers - Network & CCTV Field Guide")
p3.add_page()
p3.section(
    "1. Switch Ports, VLANs & Link Speeds",
    "If a Gigabit link negotiates at 100 Mbps, inspect Cat5e/Cat6 patch cables and RJ45 termination first. Managed switches use 802.1Q VLAN tags for trunk uplinks and untagged ports for endpoint devices.",
)
p3.simple_table(
    ["Symptom", "Primary Check", "Escalation Path"],
    [
        ["Link stuck at 100 Mbps", "Cable pair & port LEDs", "Replace patch lead"],
        ["NVR continuous beep", "HDD health & storage full", "Onsite engineer check"],
        ["IP camera offline", "PoE budget & subnet IP", "Verify switch & camera"],
    ],
    [50, 70, 70],
)
p3.add_page()
p3.section(
    "2. Remote Viewing & Backup Export",
    "To export CCTV recordings for an incident, insert a FAT32-formatted USB drive into the NVR, choose the camera channel and time range under Backup, and verify playback before closing the ticket.",
)
p3.output("docs/network_cctv_sop.pdf")
print("Generated 3 PDFs in docs/")
