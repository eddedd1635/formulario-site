import os
from io import BytesIO
from datetime import datetime
from flask import Flask, render_template, request, make_response
from werkzeug.utils import secure_filename
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from PIL import Image, ImageOps, ImageDraw

# ---------------- Config ----------------
app = Flask(__name__)
UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

# ---------------- Helpers ----------------
def allowed_filename(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_EXT

def make_circular_image(source_path, dest_path, size_px=800):
    """
    Faz crop central, redimensiona e aplica máscara circular (PNG com alpha).
    """
    img = Image.open(source_path).convert("RGBA")
    img = ImageOps.fit(img, (size_px, size_px), centering=(0.5, 0.5))
    mask = Image.new('L', (size_px, size_px), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size_px, size_px), fill=255)
    img.putalpha(mask)
    img.save(dest_path, format="PNG")

def draw_wrapped_text(canvas_obj, text, x, y, max_w, fontname, fontsize, leading):
    """
    Quebra texto por palavras em width max_w; retorna novo y.
    """
    if not text:
        return y
    canvas_obj.setFont(fontname, fontsize)
    words = str(text).split()
    line = ""
    for w in words:
        test = (line + " " + w).strip()
        width = pdfmetrics.stringWidth(test, fontname, fontsize)
        if width <= max_w:
            line = test
        else:
            canvas_obj.drawString(x, y, line)
            y -= leading
            line = w
    if line:
        canvas_obj.drawString(x, y, line)
        y -= leading
    return y

# ---------------- Rotas ----------------
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/gerar_pdf", methods=["POST"])
def gerar_pdf():
    # recebe dados
    dados = {
        "nome": request.form.get("nome", "").strip(),
        "email": request.form.get("email", "").strip(),
        "contato": request.form.get("contato", "").strip(),
        "objetivo": request.form.get("objetivo", "").strip(),
        "formacao": request.form.get("formacao", "").strip(),
        "experiencia": request.form.get("experiencia", "").strip(),
        "habilidades": request.form.get("habilidades", "").strip(),
        "cursos": request.form.get("cursos", "").strip(),
        "template": request.form.get("template_escolhido", "template1").strip()
    }
    incluir_logo = request.form.get("incluir_logo")  # 'on' se marcado, None se não

    # recebe e salva foto (opcional)
    foto_file = request.files.get("foto")
    foto_filename = None
    circular_path = None
    if foto_file and foto_file.filename:
        if allowed_filename(foto_file.filename):
            filename_raw = secure_filename(foto_file.filename)
            ts = datetime.now().strftime("%Y%m%d%H%M%S")
            filename = f"{ts}_{filename_raw}"
            saved_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            foto_file.save(saved_path)
            foto_filename = filename
            # gera circular PNG
            name_wo_ext = os.path.splitext(filename)[0]
            circular_name = f"{name_wo_ext}_circle.png"
            circular_path = os.path.join(app.config["UPLOAD_FOLDER"], circular_name)
            try:
                make_circular_image(saved_path, circular_path, size_px=800)
            except Exception:
                circular_path = saved_path
        else:
            foto_filename = None
            circular_path = None

    # Gera PDF em memória
    buffer = BytesIO()
    largura, altura = A4
    p = canvas.Canvas(buffer, pagesize=A4)

    # 1) desenha o fundo de acordo com o template escolhido
    # espera arquivos: static/fundos/template1_fundos.png, template2_fundos.png, template3_fundos.png
    fundo_name = f"{dados['template']}_fundos.png"  # ex: template1_fundos.png
    fundo_path = os.path.join("static", "fundos", fundo_name)
    if os.path.exists(fundo_path):
        try:
            p.drawImage(fundo_path, 0, 0, width=largura, height=altura)
        except Exception:
            pass

    # layout
    margem_x = 20 * mm
    logo_w = 28 * mm
    logo_h = 28 * mm

    # FOTO no lado esquerdo (como pediu)
    photo_w = 36 * mm
    photo_h = photo_w
    photo_x = margem_x
    # deslocamento vertical em px convertido para mm; aqui usamos 40px total (aprox 10.583 mm) — ajuste se quiser
    delta_px_mm = 10.5833333333
    name_y = altura - 28 * mm
    photo_top_y = name_y + (6 * mm) + (delta_px_mm * mm)
    photo_y = photo_top_y - photo_h

    # se incluir logo, coloca à direita da foto; senão texto começa após foto
    logo_path = os.path.join("static", "logo.png")
    if incluir_logo and os.path.exists(logo_path):
        logo_x = photo_x + photo_w + 6 * mm
        try:
            p.drawImage(logo_path, logo_x, altura - margem_x - logo_h, width=logo_w, height=logo_h, mask='auto')
        except Exception:
            pass
        text_start_x = logo_x + logo_w + 6 * mm
    else:
        text_start_x = photo_x + photo_w + 6 * mm

    text_right_limit = largura - margem_x
    max_text_width = text_right_limit - text_start_x

    # desenha nome (wrap se necessário)
    p.setFont("Helvetica-Bold", 24)
    name_width = pdfmetrics.stringWidth(dados["nome"], "Helvetica-Bold", 24)
    current_y = name_y
    if name_width <= max_text_width:
        p.drawString(text_start_x, name_y, dados["nome"])
        current_y = name_y - (10 * mm)
    else:
        current_y = draw_wrapped_text(p, dados["nome"], text_start_x, name_y, max_text_width, "Helvetica-Bold", 18, 9 * mm)

    # email / contato
    current_y = draw_wrapped_text(p, f"Email: {dados['email']}", text_start_x, current_y, max_text_width, "Helvetica", 12, 7 * mm)
    current_y = draw_wrapped_text(p, f"Contato: {dados['contato']}", text_start_x, current_y, max_text_width, "Helvetica", 12, 7 * mm)
    current_y -= 6 * mm

    # desenha foto POR ÚLTIMO (sobre o fundo)
    if circular_path and os.path.exists(circular_path):
        try:
            p.drawImage(circular_path, photo_x, photo_y, width=photo_w, height=photo_h, mask='auto')
        except Exception:
            try:
                original_path = os.path.join(app.config["UPLOAD_FOLDER"], foto_filename) if foto_filename else None
                if original_path and os.path.exists(original_path):
                    p.drawImage(original_path, photo_x, photo_y, width=photo_w, height=photo_h, mask='auto')
            except Exception:
                pass

    # função para imprimir seções
    def secao(titulo, texto):
        nonlocal current_y
        if not texto:
            return
        if current_y < 40 * mm:
            p.showPage()
            current_y = altura - 30 * mm
        p.setFont("Helvetica-Bold", 14)
        p.drawString(margem_x, current_y, titulo)
        current_y -= 8 * mm
        current_y = draw_wrapped_text(p, texto, margem_x, current_y, largura - 2 * margem_x, "Helvetica", 12, 7 * mm)
        current_y -= 4 * mm

    secao("Objetivo Profissional", dados["objetivo"])
    secao("Formação Acadêmica", dados["formacao"])
    secao("Experiência Profissional", dados["experiencia"])
    secao("Habilidades", dados["habilidades"])
    secao("Cursos Complementares", dados["cursos"])

    p.showPage()
    p.save()
    buffer.seek(0)

    response = make_response(buffer.getvalue())
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "inline; filename=curriculo.pdf"
    return response

# run
if __name__ == "__main__":
    app.run(debug=True, port=5000)
