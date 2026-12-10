#!/usr/bin/env python3
"""Generate foto cover capybara lewat Gemini API (pengganti langkah browser).

Kunci dibaca dari variabel lingkungan GEMINI_API_KEY (jangan ditulis di file/chat).

Pemakaian:
  python3 tools/cover_gemini.py --nama 2026-12-10_01_tes --prompt "wearing a green hoodie, cozy home office, calm smile"
  python3 tools/cover_gemini.py --tes            # satu foto uji, tanpa menulis ke bank
Hasil: foto/<nama>.jpeg + satu baris di foto/bank-foto.csv
Model bisa diganti: GEMINI_IMAGE_MODEL (bawaan: gemini-3.1-flash-image / nano banana 2.1)
"""
import argparse, base64, csv, hashlib, json, os, sys, urllib.request, urllib.error, datetime

BASE = ("Generate an image, aspect ratio 4:5 portrait. Realistic photo of a capybara {desc}. "
        "Soft blurred background. Keep the top 40% of the image as plain, softly blurred empty wall. "
        "No text or logos.")
HERE = os.path.dirname(os.path.abspath(__file__))
FOTO = os.path.join(HERE, "..", "foto")
MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")

def generate(prompt, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"]}}
    req = urllib.request.Request(url, json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        sys.exit(f"GAGAL HTTP {e.code}: {e.read().decode()[:300]}")
    for c in r.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d:
                return base64.b64decode(d["data"]), d.get("mimeType", "image/jpeg")
    sys.exit("GAGAL: tidak ada gambar di respons: " + json.dumps(r)[:300])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nama"); ap.add_argument("--prompt", default="wearing a sweater, cozy room, calm smile")
    ap.add_argument("--tes", action="store_true")
    a = ap.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("GAGAL: GEMINI_API_KEY belum ada di environment.")
    if not a.tes and not a.nama:
        sys.exit("GAGAL: isi --nama (atau pakai --tes).")
    data, mime = generate(BASE.format(desc=a.prompt), key)
    ext = "png" if "png" in mime else "jpeg"
    if a.tes:
        out = f"/tmp/tes_capybara.{ext}"
        open(out, "wb").write(data); print("OK tes:", out, len(data), "byte"); return
    os.makedirs(FOTO, exist_ok=True)
    md5 = hashlib.md5(data).hexdigest()
    csvp = os.path.join(FOTO, "bank-foto.csv")
    rows = list(csv.reader(open(csvp))) if os.path.exists(csvp) else []
    if any(md5 in r for r in rows):
        sys.exit("DUP: foto identik sudah ada di bank.")
    out = os.path.join(FOTO, f"{a.nama}.{ext}")
    open(out, "wb").write(data)
    with open(csvp, "a", newline="") as f:
        w = csv.writer(f)
        if not rows: w.writerow(["file", "deskripsi", "dibuat", "terakhir_dipakai", "md5"])
        w.writerow([os.path.basename(out), a.prompt, datetime.date.today().isoformat(), "", md5])
    print("OK:", out)

if __name__ == "__main__":
    main()
