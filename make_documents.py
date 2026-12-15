from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).parent / "documents"
ROOT.mkdir(exist_ok=True)

def drawing(revision, bore):
    pdf = canvas.Canvas(str(ROOT / f"drawing-{revision}.pdf"), pagesize=landscape(A4))
    w, h = landscape(A4)
    pdf.setTitle(f"MB-247 Revision {revision}")
    pdf.setStrokeColor(HexColor("#233a34"))
    pdf.rect(26, 26, w-52, h-52)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(48, h-62, "MB-247 | Motor mounting bracket")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, h-83, "ORTHOGRAPHIC VIEWS | Dimensions in mm | Do not scale")
    pdf.setLineWidth(1.5)
    pdf.roundRect(145, 230, 310, 175, 10)
    for x,y,r in [(193,273,10),(193,362,10),(407,273,10),(407,362,10),(300,317,30)]:
        pdf.circle(x, y, r)
        pdf.setDash(4,2)
        pdf.line(x-r-6,y,x+r+6,y)
        pdf.line(x,y-r-6,x,y+r+6)
        pdf.setDash()
    pdf.rect(145, 157, 310, 25)
    pdf.setLineWidth(.7)
    def dim(x1,y1,x2,y2,tx,ty,caption):
        pdf.line(x1,y1,x2,y2)
        for x,y in ((x1,y1),(x2,y2)):
            pdf.line(x-3,y-4,x+3,y+4)
        pdf.drawString(tx,ty,caption)
    dim(145,428,455,428,272,437,"100.00 +/- 0.20")
    dim(119,230,119,405,62,320,"56.00")
    dim(477,157,477,182,488,163,"8.00")
    pdf.line(320,340,363,383)
    pdf.drawString(321,393,f"BORE: DIA {bore} +/- 0.05")
    pdf.drawString(146,211,"FRONT")
    pdf.drawString(146,140,"SIDE")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(560,425,"Manufacturing notes")
    pdf.setFont("Helvetica", 11)
    for i,line in enumerate(["1. Break sharp edges 0.2 max.","2. Mask center bore before finish.","3. Supply material test certificate.","4. Four mounting holes, DIA 6.50.","5. Consult drawing revision on PO."]):
        pdf.drawString(560,401-i*22,line)
    pdf.line(26,116,w-26,116)
    pdf.line(435,26,435,116)
    pdf.setFont("Helvetica", 12)
    for x,y,t in [(48,90,"Drawing number: MB-247"),(48,65,f"Revision: {revision}"),(48,42,"Part: Motor mounting bracket"),(460,90,"Material: 6061-T6"),(460,65,"Finish: Clear anodize"),(460,42,"Certificate required: Yes")]:
        pdf.drawString(x,y,t)
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawRightString(w-40,42,"Synthetic engineering drawing | 1 / 1")
    pdf.save()

def quote(filename, brand, lines, color):
    pdf = canvas.Canvas(str(ROOT / filename), pagesize=A4)
    w,h = A4
    pdf.setTitle(f"{brand} quote")
    pdf.setFillColor(HexColor(color))
    pdf.rect(0,h-127,w,127,fill=1,stroke=0)
    pdf.setFillColor(HexColor("#ffffff"))
    pdf.setFont("Helvetica-Bold",25)
    pdf.drawString(46,h-65,brand)
    pdf.setFont("Helvetica",11)
    pdf.drawString(47,h-91,"CNC machining | Commercial quotation")
    pdf.setFillColor(HexColor("#21342e"))
    for i,line in enumerate(lines):
        pdf.setFont("Helvetica-Bold" if i==0 else "Helvetica",13 if i==0 else 11)
        pdf.drawString(47,h-173-i*28,line)
        pdf.setStrokeColor(HexColor("#dce4df"))
        pdf.line(47,h-182-i*28,w-47,h-182-i*28)
    pdf.setFont("Helvetica-Oblique",10)
    pdf.drawString(47,51,"Synthetic supplier document for demonstration | 1 / 1")
    pdf.save()

drawing("B","20.00")
drawing("C","21.00")
quote("atlas.pdf","Atlas CNC",["Quotation: ATL-247","Supplier: Atlas CNC","Drawing: MB-247 Rev B","Stock: 6061-T6","Surface treatment: Clear anodize","Qty: 120 pcs","Currency: INR","Price each: INR 436","Tooling: INR 2,500","Freight: INR 1,200","Dispatch: 8 days","MTC: Included","Revision sender: atlas.example"],"#254e3c")
quote("forge.pdf","ForgeWorks",["Quote ID: FW-502","Vendor: ForgeWorks","Drawing reference: MB-247 Revision C","Material: 6061-T6","Finish: Clear anodize","Quantity: 120 pieces","Currency: INR","Unit price: INR 485","Setup fee: INR 2,100","Shipping: INR 1,600","Lead time: 10 days","Material certificate: Supplied","Revision sender: forgeworks.example"],"#253854")
quote("vector.pdf","Vector Precision",["Offer number: VP-101","Supplier: Vector Precision","Print: MB-247 Rev C","Alloy: 6061-T6","Finish: Clear anodize","Batch size: 120","Currency: INR","Rate per part: INR 470","Fixture fee: INR 5,100","Carriage: INR 1,500","Delivery: 9 days","Certificate: Yes","Revision sender: vector.example"],"#624335")

(ROOT / "rfq.txt").write_text("RFQ: RFQ-0247\nRequired quantity: 120\nRequired delivery: 12 days\nCurrency: INR\n")
(ROOT / "revision.eml").write_text(
    "From: sales@forgeworks.example\nTo: buyer@example.org\n"
    "Date: Thu, 10 Dec 2026 10:30:00 +0530\nSubject: FW-502 delivery revision\n"
    "Content-Type: text/plain; charset=utf-8\n\n"
    "Hi,\nPlease use this delivery revision for the motor bracket order.\n"
    "Quote reference: FW-502\nSupplier: ForgeWorks\nRevised lead time: 18 days\n"
    "Everything else in our original quote is unchanged.\nThanks,\nForgeWorks sales\n"
)

quote("forge-commercial.pdf","ForgeWorks",[
    "Quote ID: FW-502", "Vendor: ForgeWorks", "Drawing reference: MB-247 Revision C",
    "Material: 6061-T6", "Finish: Clear anodize", "Quantity: 120 pieces", "Currency: INR",
    "Unit price: INR 485", "Setup fee: INR 2,100", "Material certificate: Supplied",
    "Revision sender: forgeworks.example", "Collection is available at our Pune plant.",
    "We will deliver within 10 calendar days from your purchase order.",
    "Our firm freight charge is INR 1,600 to your site.",
], "#253854")
