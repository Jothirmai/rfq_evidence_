"""Compose a 90-second narrated walkthrough from verified demo screenshots."""
import html
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).parent
SCENES = [
    (14, "The buyer gets the decision first", "rfq-live-start.png", "A live RFQ review with inference pending",
     "This quote leaves freight unresolved. The deterministic verifier recommends the eligible backup supplier and shows its sources. The buyer can continue reviewing while a local model looks for another passage."),
    (15, "The model adds a cited passage", "rfq-live-ready.png", "Page three explains the freight exception",
     "The background result points at the clause that charges freight at actuals. It is a reviewer suggestion tied to the same document snapshot. The original eligibility decision and deterministic evidence stay visible."),
    (15, "Keep the review responsive under load", "rfq-live-start.png", "Bounded work, duplicate requests merged",
     "The service merges duplicate requests and caps pending work. An unknown citation and a provider timeout both fall back to deterministic evidence. The worker receives passages, with no access to the award decision."),
    (15, "Time the evidence search", "rfq-study-review.png", "A counterbalanced review exercise",
     "The timing exercise gives each reviewer eight questions. Each case appears once per reviewer, and the two cohorts switch the comparison mode. The browser records elapsed visible time, selected evidence, search activity and skips."),
    (14, "An independent layout tests the parser", None, "A public CNC template with a dense bill of materials",
     "An independently published full PDF shows a machining lot, tooling, finish and quality costs. The verifier reconciles fourteen thousand eight hundred fifty dollars and reads part revision D. The model found an earlier row that also identifies revision D."),
    (17, "The remaining proof is buyer impact", None, "A live workflow and a study that can measure it",
     "The prototype now has a usable low-latency decision path and a timed comparison protocol. Current tests use synthetic bundles and an external template. A defensible buyer time saving still requires real participants and permissioned supplier documents."),
]
REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK = "#f0f6ef"
MUTED = "#afc8bd"
ACCENT = "#c1edb2"

def font(size, strong=False):
    return ImageFont.truetype(BOLD if strong else REGULAR, size)

def wrapped(draw, sentence, max_width, typeface):
    lines, line = [], ""
    for word in sentence.split():
        candidate = (line + " " + word).strip()
        if line and draw.textlength(candidate, font=typeface) > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line]


def panel(index, scene, assets):
    duration, title, screenshot, takeaway, narration = scene
    frame = Image.new("RGB", (1440, 810), "#102622")
    draw = ImageDraw.Draw(frame)
    draw.text((64, 28), "RFQ EVIDENCE LAB", fill=ACCENT, font=font(19, True))
    draw.text((1220, 27), f"{index + 1:02d} / {len(SCENES):02d}", fill=MUTED, font=font(19))
    draw.text((62, 59), title, fill=INK, font=font(44, True))
    draw.text((64, 124), takeaway, fill=MUTED, font=font(22))
    draw.line((64, 166, 1376, 166), fill="#36544b", width=2)
    if screenshot:
        original = Image.open(assets / screenshot).convert("RGB")
        if screenshot in {"rfq-live-start.png", "rfq-live-ready.png", "rfq-study-review.png"}:
            original = original.crop((70, 192, 1170, 755))
        visual = ImageOps.contain(original, (1270, 328 if screenshot == "audit.png" else 450))
        left, top = (1440 - visual.width) // 2, 188
        draw.rounded_rectangle((left - 3, top - 3, left + visual.width + 3, top + visual.height + 3),
                               radius=7, fill="#4c6b60")
        frame.paste(visual, (left, top))
        if screenshot == "audit.png":
            draw.rounded_rectangle((64, 529, 1376, 647), radius=12, fill="#233e36", outline="#598777", width=2)
            draw.text((88, 550), "Model citation: “Delivery: To be agreed after PO”", fill=INK, font=font(27, True))
            draw.text((88, 590), "Verifier: no committed number of days. Hold the quote.", fill=ACCENT, font=font(23))
    else:
        cards = ([(64, "$14,850", "RECONCILED LOT TOTAL"), (510, "250", "PARTS IN THE LOT"), (956, "D", "MACHINED PART REVISION")]
                 if index == 4 else [(64, "8", "COMPLETE SYNTHETIC RFQS"), (510, "2", "COUNTERBALANCED COHORTS"), (956, "0", "TIMED BUYER SESSIONS")])
        for x, metric, label in cards:
            draw.rounded_rectangle((x, 215, x + 408, 390), fill="#203b33", radius=14, outline="#466a5a", width=2)
            draw.text((x + 24, 238), metric, fill=ACCENT, font=font(62, True))
            draw.text((x + 24, 335), label, fill=INK, font=font(17, True))
        first = "Source: Untax fillable CNC template." if index == 4 else "Keep live decisions independent of inference."
        second = "Setup, machining, finish, and inspection reconcile exactly." if index == 4 else "Collect actual buyer timings before making a savings claim."
        draw.text((64, 472), first, fill=INK, font=font(26, True))
        draw.text((64, 522), second, fill=MUTED, font=font(23))
    draw.rounded_rectangle((64, 663, 1376, 777), fill="#1b342d", radius=10)
    for row, line in enumerate(wrapped(draw, narration, 1240, font(22))):
        draw.text((88, 682 + row * 28), line, font=font(22), fill=INK)
    draw.rectangle((64, 793, 64 + int(1312 * sum(s[0] for s in SCENES[:index+1]) / 90), 796), fill=ACCENT)
    return frame


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *map(str, args)], check=True)


def render(assets):
    with tempfile.TemporaryDirectory(prefix="rfq-recording-") as temporary:
        work = Path(temporary)
        concat = []
        for index, scene in enumerate(SCENES):
            duration, _, _, _, narration = scene
            still, speech, audio, clip = (work / f"{index}.{suffix}" for suffix in ("png", "txt", "wav", "mp4"))
            panel(index, scene, assets).save(still)
            speech.write_text(narration)
            ffmpeg("-f", "lavfi", "-i", f"flite=textfile={speech}:voice=slt", audio)
            seconds = float(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=nw=1:nk=1", str(audio),
            ], text=True))
            pace = max(1.03, seconds / (duration - .55))
            ffmpeg("-loop", 1, "-framerate", 24, "-i", still, "-i", audio,
                   "-af", f"atempo={pace:.3f},apad",
                   "-t", duration, "-c:v", "libx264", "-crf", 21, "-threads", 3, "-preset", "fast",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", 48000, clip)
            concat.append(f"file '{clip}'")
        manifest = work / "concat.txt"
        manifest.write_text("\n".join(concat) + "\n")
        ffmpeg("-f", "concat", "-safe", 0, "-i", manifest, "-c", "copy", "-movflags", "+faststart",
               ROOT / "rfq-walkthrough.mp4")
    path = ROOT / "index.html"
    marker = '<div id="transcript">'
    before, after = path.read_text().split(marker, 1)
    transcript = "".join("<p>" + html.escape(scene[-1]) + "</p>" for scene in SCENES)
    path.write_text(before + marker + transcript + "</div>" + after.split("</div>", 1)[1])

if __name__ == "__main__":
    render(Path(sys.argv[1]))
