from email.parser import BytesParser
from email.policy import default
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from urllib.parse import quote

from gerar_controle import DEFAULT_OUTPUT_NAME, fill_document


BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "logo.png"
ACADEMIA_PATH = BASE_DIR / "academia.jpg"
MAX_UPLOAD_SIZE = 50 * 1024 * 1024


PAGE = b"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Gerador de Controle</title>
  <link rel="icon" href="/logo.png">
  <style>
    :root {
      color-scheme: light;
      --ink: #111827;
      --muted: #667085;
      --line: #d0d5dd;
      --paper: #ffffff;
      --field: #f8fafc;
      --gold: #f4c430;
      --red: #b42318;
      --green: #146c43;
      --blue: #1d4ed8;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      min-height: 100vh;
      font-family: Arial, Helvetica, sans-serif;
      color: var(--ink);
      background: linear-gradient(180deg, #f5f7fb 0%, #eef2f7 100%);
      padding-bottom: 52px;
    }

    .shell {
      position: relative;
      width: min(940px, calc(100% - 32px));
      margin: 0 auto;
      padding: 36px 0;
    }

    header {
      display: flex;
      align-items: center;
      gap: 16px;
      margin-bottom: 22px;
    }

    .logo {
      width: 72px;
      height: 72px;
      object-fit: contain;
      flex: 0 0 auto;
    }

    .academy {
      position: absolute;
      top: 28px;
      right: 0;
      width: 76px;
      height: 92px;
      object-fit: cover;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: #ffffff;
      box-shadow: 0 12px 28px rgba(15, 23, 42, 0.13);
    }

    h1 {
      margin: 0;
      font-size: 28px;
      line-height: 1.15;
      letter-spacing: 0;
    }

    .subtitle {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.4;
    }

    main {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 300px;
      gap: 18px;
      align-items: start;
    }

    .panel,
    .side {
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 18px 38px rgba(15, 23, 42, 0.08);
    }

    .panel {
      padding: 24px;
    }

    .side {
      padding: 18px;
    }

    label {
      display: block;
      margin-bottom: 8px;
      font-weight: 700;
      font-size: 14px;
    }

    .drop {
      display: grid;
      place-items: center;
      min-height: 190px;
      border: 2px dashed #98a2b3;
      border-radius: 8px;
      background: var(--field);
      text-align: center;
      padding: 22px;
    }

    input[type="file"] {
      width: 100%;
      max-width: 360px;
      padding: 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #ffffff;
      font-size: 14px;
    }

    .actions {
      display: flex;
      gap: 12px;
      align-items: center;
      justify-content: flex-end;
      margin-top: 18px;
      flex-wrap: wrap;
    }

    button {
      border: 0;
      border-radius: 8px;
      background: var(--blue);
      color: #ffffff;
      min-height: 46px;
      padding: 0 18px;
      font-weight: 700;
      font-size: 15px;
      cursor: pointer;
    }

    button:hover {
      filter: brightness(0.95);
    }

    .hint {
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
      margin: 10px 0 0;
    }

    .status {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      color: var(--green);
      font-weight: 700;
      font-size: 14px;
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
      background: var(--green);
    }

    .side h2 {
      margin: 0 0 12px;
      font-size: 16px;
      letter-spacing: 0;
    }

    .side p {
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.45;
    }

    .pill {
      display: inline-flex;
      align-items: center;
      min-height: 30px;
      padding: 0 10px;
      border-radius: 999px;
      background: #fff7d6;
      color: #7a4d00;
      font-size: 13px;
      font-weight: 700;
    }

    .powered {
      position: fixed;
      left: 50%;
      bottom: 14px;
      transform: translateX(-50%);
      width: min(560px, calc(100% - 32px));
      text-align: center;
      color: #475467;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0;
    }

    @media (max-width: 760px) {
      .shell {
        width: min(100% - 22px, 940px);
        padding: 18px 0;
      }

      header {
        align-items: flex-start;
      }

      .logo {
        width: 58px;
        height: 58px;
      }

      .academy {
        width: 52px;
        height: 64px;
        top: 18px;
        right: 0;
      }

      header {
        padding-right: 60px;
      }

      h1 {
        font-size: 23px;
      }

      main {
        grid-template-columns: 1fr;
      }

      .panel {
        padding: 18px;
      }

      .actions {
        justify-content: stretch;
      }

      button {
        width: 100%;
      }
    }
  </style>
</head>
<body>
  <div class="shell">
    <img class="academy" src="/academia.jpg" alt="">
    <header>
      <img class="logo" src="/logo.png" alt="">
      <div>
        <h1>Gerador de Controle</h1>
        <p class="subtitle">Selecione a planilha de controle e baixe o documento Word preenchido.</p>
      </div>
    </header>

    <main>
      <section class="panel">
        <form action="/gerar" method="post" enctype="multipart/form-data">
          <label for="planilha">Planilha .xlsx</label>
          <div class="drop">
            <div>
              <input id="planilha" name="planilha" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" required>
              <p class="hint">Use uma planilha no mesmo formato do controle atual.</p>
            </div>
          </div>
          <div class="actions">
            <span class="status"><span class="dot"></span>Pronto para gerar</span>
            <button type="submit">Gerar DOCX</button>
          </div>
        </form>
      </section>

      <aside class="side">
        <h2>Saida</h2>
        <p>O arquivo gerado sera baixado como documento Word.</p>
        <span class="pill">controle_preenchido.docx</span>
      </aside>
    </main>
  </div>
  <footer class="powered">powered by: CAD PM Higor Marques</footer>
</body>
</html>
"""


def safe_filename(name):
    cleaned = Path(name or "planilha.xlsx").name
    return cleaned if cleaned.lower().endswith(".xlsx") else "planilha.xlsx"


def parse_upload(handler):
    content_type = handler.headers.get("Content-Type", "")
    content_length = int(handler.headers.get("Content-Length", "0") or "0")

    if content_length <= 0:
        raise ValueError("Nenhum arquivo foi enviado.")
    if content_length > MAX_UPLOAD_SIZE:
        raise ValueError("Arquivo muito grande. Limite: 50 MB.")
    if "multipart/form-data" not in content_type:
        raise ValueError("Formulario invalido.")

    body = handler.rfile.read(content_length)
    mime_body = (
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
        + body
    )
    message = BytesParser(policy=default).parsebytes(mime_body)

    for part in message.iter_parts():
        if part.get_param("name", header="content-disposition") != "planilha":
            continue
        filename = safe_filename(part.get_filename())
        data = part.get_payload(decode=True) or b""
        if not data:
            raise ValueError("A planilha enviada esta vazia.")
        return filename, data

    raise ValueError("Selecione uma planilha .xlsx.")


class AppHandler(BaseHTTPRequestHandler):
    server_version = "GeradorControleWeb/1.0"

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send_bytes(PAGE, "text/html; charset=utf-8")
            return
        if self.path == "/logo.png" and LOGO_PATH.exists():
            self.send_bytes(LOGO_PATH.read_bytes(), "image/png")
            return
        if self.path == "/academia.jpg" and ACADEMIA_PATH.exists():
            self.send_bytes(ACADEMIA_PATH.read_bytes(), "image/jpeg")
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        if self.path != "/gerar":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            filename, data = parse_upload(self)
            with TemporaryDirectory() as temp_dir:
                temp_dir = Path(temp_dir)
                input_path = temp_dir / filename
                output_path = temp_dir / DEFAULT_OUTPUT_NAME
                input_path.write_bytes(data)
                fill_document(input_path, output_path)
                result = output_path.read_bytes()

            download_name = quote(DEFAULT_OUTPUT_NAME)
            self.send_response(HTTPStatus.OK)
            self.send_header(
                "Content-Type",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
            self.send_header(
                "Content-Disposition",
                f"attachment; filename*=UTF-8''{download_name}",
            )
            self.send_header("Content-Length", str(len(result)))
            self.end_headers()
            self.wfile.write(result)
        except Exception as exc:
            self.send_error_page(str(exc))

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

    def send_bytes(self, content, content_type):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_error_page(self, message):
        escaped = (
            message.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )
        content = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Erro ao gerar</title>
  <style>
    body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; background: #f5f7fb; color: #111827; }}
    main {{ width: min(680px, calc(100% - 32px)); margin: 48px auto; background: #fff; border: 1px solid #d0d5dd; border-radius: 8px; padding: 24px; }}
    h1 {{ margin: 0 0 10px; font-size: 24px; }}
    p {{ color: #667085; line-height: 1.45; }}
    a {{ display: inline-flex; align-items: center; min-height: 42px; padding: 0 14px; border-radius: 8px; background: #1d4ed8; color: #fff; text-decoration: none; font-weight: 700; }}
  </style>
</head>
<body>
  <main>
    <h1>Nao foi possivel gerar o documento</h1>
    <p>{escaped}</p>
    <a href="/">Voltar</a>
  </main>
</body>
</html>""".encode("utf-8")
        self.send_response(HTTPStatus.BAD_REQUEST)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"Gerador de Controle Web aberto em http://127.0.0.1:{port}")
    for address in local_addresses():
        print(f"Na mesma rede: http://{address}:{port}")
    print("Pressione Ctrl+C para encerrar.")
    server.serve_forever()


def local_addresses():
    addresses = []
    try:
        hostname = socket.gethostname()
        for item in socket.getaddrinfo(hostname, None, family=socket.AF_INET):
            address = item[4][0]
            if address and not address.startswith("127.") and address not in addresses:
                addresses.append(address)
    except OSError:
        pass
    return addresses


if __name__ == "__main__":
    main()
