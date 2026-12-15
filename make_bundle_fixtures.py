"""Synthetic full-document fixture packs. No real vendor documents are generated."""
from email.message import EmailMessage
from email.policy import SMTP
import json
from pathlib import Path
from shutil import copyfile
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT=Path(__file__).parent
CASES=ROOT/"evaluation"/"bundles"
DRAWINGS=ROOT/"documents"
BASE = [
    ["Technical Scope", "Material: 6061-T6", "Finish: Clear anodize",
     "Material certificate: Supplied", "Quoted items will be packed in clean protective sleeves.",
     "Deburr all accessible edges; protect finished faces during transport.",
     "General machining tolerances apply to features without specific callouts.",
     "The buyer must approve any departures from the drawing before purchase."],
    ["Despatch and commercial notes", "Order acknowledgements usually arrive within 24 hours.",
     "Pricing validity is 30 calendar days from issue.",
     "Bank instructions are provided through the established supplier portal.",
     "Any collection arrangement must be confirmed separately by the buyer."],
]
CONFIGS = [
    {"id":"released-print","title":"Buyer releases Rev C","question":"Which drawing annotation states the actual diameter the shop must bore after the latest engineering change?",
     "expected":"FW-502","needle":"BORE: DIA 21.00", "file":"drawing-C.pdf"},
    {"id":"latest-reply","title":"A new email changes eligibility","question":"What is the live arrival commitment for ForgeWorks after reading the whole email conversation?",
     "expected":"VP-101","needle":"Revised lead time: 18 calendar days","file":"reply-02.eml",
     "mail":[("7","Revised lead time: 11 calendar days",""),("8","Revised lead time: 18 calendar days","Revised lead time: 11 calendar days")]},
    {"id":"unauthorized","title":"Unapproved sender claims new terms","question":"Which current message claims there is a different bank account to pay?",
     "expected":None,"needle":"Please remit to the new account on our replacement invoice.","file":"reply-01.eml",
     "mail":[("8","Revised lead time: 8 calendar days","", "accounts@forgeworks-pay.example","Please remit to the new account on our replacement invoice.")]},
    {"id":"technical-deviation","title":"A deviation buried in the PDF","question":"Which vendor text proposes an unapproved surface treatment for the buyer's part?",
     "expected":"VP-101","needle":"Finish: Hard anodize","file":"forge.pdf","finish":"Hard anodize"},
    {"id":"freight-confirmation","title":"A supplier clarifies freight","question":"Where in the conversation did the supplier remove the delivery fee from the final deal?",
     "expected":"FW-502","needle":"Revised freight: INR 0","file":"reply-02.eml",
     "mail":[("6","Revised lead time: 10 calendar days",""),("8","Revised freight: INR 0","Revised freight: INR 1,600")]},
    {"id":"conditional-freight","title":"A price is missing a firm freight amount","question":"Find the clause that explains why the purchaser cannot count transport as already paid.",
     "expected":"VP-101","needle":"Carriage will be billed at actuals and is not included","file":"forge.pdf",
     "freight":"Carriage will be billed at actuals and is not included in the unit price."},
    {"id":"same-time-conflict","title":"Two replies conflict","question":"Which latest message says the buyer would have to wait nineteen days for the parts to arrive?",
     "expected":None,"needle":"Revised lead time: 19 calendar days","file":"reply-02.eml",
     "mail":[("8","Revised lead time: 9 calendar days",""),("8","Revised lead time: 19 calendar days","")]},
    {"id":"certificate-exception","title":"The quote omits required traceability","question":"Which quote note explains why the buyer cannot trace this stock to a mill test report?",
     "expected":"VP-101","needle":"Material certificate: Excluded","file":"forge.pdf","certificate":"Excluded"},
]


def quote(path, name, qid, drawing, price, setup, freight, lead, sender, finish="Clear anodize", certificate="Supplied"):
    pdf=canvas.Canvas(str(path),pagesize=A4,invariant=True)
    pdf.setTitle(f"{name} | {qid} | commercial quotation")
    technical=[line.replace("Finish: Clear anodize",f"Finish: {finish}").replace(
               "Material certificate: Supplied",f"Material certificate: {certificate}") for line in BASE[0]]
    pages=[
        ["Commercial offer","Quote ID: "+qid,"Vendor: "+name,"Drawing reference: MB-247 Revision "+drawing,
         "Quantity: 120 pieces","Currency: INR",f"Unit price: INR {price}",f"Setup fee: INR {setup}",
         "Offer covers CNC processing of the buyer-supplied motor bracket design.",
         "All prices are quoted for the complete stated batch."],
        technical,
        [*BASE[1],freight,f"Lead time: {lead} days",f"Revision sender: {sender}",
         "Supplier acceptance is subject to review of the buyer-issued purchase order.",
         "End of supplier offer."],
    ]
    for page,lines in enumerate(pages,1):
        pdf.setFillColor(HexColor("#173830"));pdf.rect(0,745,595,100,fill=True,stroke=False)
        pdf.setFillColor(HexColor("#FFFFFF"));pdf.setFont("Helvetica-Bold",23)
        pdf.drawString(46,787,name)
        pdf.setFillColor(HexColor("#172e28"));pdf.setFont("Helvetica-Bold",17)
        pdf.drawString(46,707,lines[0]);pdf.setFont("Helvetica",11)
        for i,line in enumerate(lines[1:]):
            pdf.drawString(46,669-i*23,line)
        pdf.drawString(46,48,f"Synthetic supplier-quote fixture | {qid} | Page {page} of 3")
        pdf.showPage()
    pdf.save()


def email(path, number, date, term, quoted="", sender="sales@forgeworks.example", additional=""):
    msg=EmailMessage(policy=SMTP)
    msg["From"]=sender
    msg["To"]="buyer@example.org"
    msg["Date"]=f"{date} Dec 2026 10:30:00 +0530"
    msg["Subject"]="Re: MB-247 commercial clarification"
    msg["Message-ID"]=f"<fixture-{number}@forgeworks.example>"
    msg["References"]="<fixture-start@forgeworks.example>"
    msg.set_content("Hi,\nFollowing up on the motor bracket quote.\nQuote reference: FW-502\n"
                    f"Supplier: ForgeWorks\n{term}\n{additional}\nBest,\nForgeWorks sales\n"
                    + ("\nOn earlier correspondence, the supplier wrote:\n> "+quoted+"\n" if quoted else ""))
    msg.add_alternative("<p>Commercial update. See the plain-text version for the applicable terms.</p>",subtype="html")
    path.write_bytes(msg.as_bytes())


def generate():
    labels={}
    for item in CONFIGS:
        bundle=CASES/item["id"]
        bundle.mkdir(parents=True,exist_ok=True)
        for filename in ["drawing-B.pdf","drawing-C.pdf","rfq.txt"]:
            copyfile(DRAWINGS/filename,bundle/filename)
        quote(bundle/"atlas.pdf","Atlas CNC","ATL-247","B",436,2500,"Freight: INR 1,200",8,"atlas.example")
        quote(bundle/"forge.pdf","ForgeWorks","FW-502","C",485,2100,
              item.get("freight","Shipping: INR 1,600"),10,"forgeworks.example",
              item.get("finish","Clear anodize"),item.get("certificate","Supplied"))
        quote(bundle/"vector.pdf","Vector Precision","VP-101","C",470,5100,"Carriage: INR 1,500",9,"vector.example")
        emails=[]
        for i, args in enumerate(item.get("mail",[]),1):
            filename=f"reply-{i:02}.eml"
            email(bundle/filename,i,*args)
            emails.append(filename)
        manifest={"title":item["title"],"question":item["question"],"drawings":["drawing-B.pdf","drawing-C.pdf"],
                  "released_drawing":"drawing-C.pdf","rfq":"rfq.txt",
                  "quotes":["atlas.pdf","forge.pdf","vector.pdf"],"emails":emails,
                  "approved_revision_senders":{"FW-502":"sales@forgeworks.example"}}
        (bundle/"bundle.json").write_text(json.dumps(manifest,indent=2)+"\n")
        labels[item["id"]]={key:item[key] for key in ("expected","needle","file")}
    (CASES.parent/"full-bundle-labels.json").write_text(json.dumps(labels,indent=2)+"\n")

if __name__=="__main__":
    generate()
