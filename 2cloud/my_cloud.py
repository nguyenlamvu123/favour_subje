import http.server, socketserver, os, io, html, base64, urllib.parse, shutil
from pyngrok import ngrok
import yaml


# ============================================================
# LOAD CONFIG
# ============================================================

CONFIG_FILE = "config.yaml"

with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)


# Server
HOST = config["server"].get("host", "0.0.0.0")
PORT = int(config["server"].get("port", 8000))


# Cloud
DIRECTORY = os.path.expanduser(
    config["cloud"]["directory"]
)

MAX_UPLOAD_SIZE = (
    float(
        config["cloud"].get(
            "max_upload_size_gb",
            10
        )
    )
    * 1024
    * 1024
    * 1024
)


# Authentication
USERNAME = str(
    config["auth"]["username"]
)

PASSWORD = str(
    config["auth"]["password"]
)


# ngrok
NGROK_ENABLED = bool(
    config["ngrok"].get(
        "enabled",
        True
    )
)

NGROK_PROTOCOL = config["ngrok"].get(
    "protocol",
    "http"
)


# ============================================================
# SETUP
# ============================================================

os.makedirs(DIRECTORY, exist_ok=True)

ROOT = os.path.realpath(DIRECTORY)


def safe_path(relative_path):
    """
    Chuyển đường dẫn tương đối thành đường dẫn tuyệt đối
    và đảm bảo không thể đi ra ngoài DIRECTORY.
    """

    relative_path = urllib.parse.unquote(relative_path)

    # Chuẩn hóa đường dẫn
    full_path = os.path.realpath(
        os.path.join(ROOT, relative_path.lstrip("/"))
    )

    # Chặn path traversal
    if full_path != ROOT and not full_path.startswith(ROOT + os.sep):
        raise PermissionError("Invalid path")

    return full_path


# ============================================================
# AUTHENTICATION
# ============================================================

def check_auth(handler):
    """
    Kiểm tra HTTP Basic Authentication.
    """

    auth = handler.headers.get("Authorization")

    if not auth:
        return False

    try:
        scheme, encoded = auth.split(" ", 1)

        if scheme.lower() != "basic":
            return False

        decoded = base64.b64decode(encoded).decode("utf-8")

        username, password = decoded.split(":", 1)

        return username == USERNAME and password == PASSWORD

    except Exception:
        return False


def request_auth(handler):
    handler.send_response(401)

    handler.send_header(
        "WWW-Authenticate",
        'Basic realm="Private Cloud"'
    )

    handler.end_headers()

    handler.wfile.write(
        b"Authentication required"
    )


# ============================================================
# HTML
# ============================================================

def page_template(title, content):

    return f"""
<!DOCTYPE html>
<html lang="vi">
<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>{html.escape(title)}</title>

<style>

body {{
    font-family: Arial, sans-serif;
    max-width: 1100px;
    margin: 30px auto;
    padding: 0 20px;
    background: #f5f5f5;
}}

.container {{
    background: white;
    padding: 25px;
    border-radius: 12px;
}}

h1 {{
    margin-top: 0;
}}

table {{
    width: 100%;
    border-collapse: collapse;
}}

td, th {{
    padding: 10px;
    border-bottom: 1px solid #ddd;
    text-align: left;
}}

a {{
    text-decoration: none;
}}

button {{
    padding: 7px 12px;
    cursor: pointer;
}}

input[type="file"] {{
    margin: 10px 0;
}}

.upload {{
    margin: 20px 0;
    padding: 15px;
    background: #f0f0f0;
    border-radius: 8px;
}}

.action {{
    margin-right: 5px;
}}

</style>

</head>

<body>

<div class="container">

{content}

</div>

</body>

</html>
"""


# ============================================================
# HTTP SERVER
# ============================================================

class CloudHandler(http.server.BaseHTTPRequestHandler):

    # --------------------------------------------------------
    # AUTH
    # --------------------------------------------------------

    def authenticate(self):

        if not check_auth(self):

            request_auth(self)

            return False

        return True


    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    def do_GET(self):

        if not self.authenticate():
            return

        parsed = urllib.parse.urlparse(self.path)

        path = parsed.path

        try:
            full_path = safe_path(path)
        except PermissionError:
            self.send_error(403, "Forbidden")
            return


        # ----------------------------------------------------
        # DOWNLOAD FILE
        # ----------------------------------------------------

        if os.path.isfile(full_path):

            self.send_file(full_path)

            return


        # ----------------------------------------------------
        # DIRECTORY
        # ----------------------------------------------------

        if os.path.isdir(full_path):

            self.show_directory(
                full_path,
                path
            )

            return


        self.send_error(404)


    # --------------------------------------------------------
    # POST
    # --------------------------------------------------------

    def do_POST(self):

        if not self.authenticate():
            return

        parsed = urllib.parse.urlparse(self.path)

        path = parsed.path

        # ----------------------------------------------------
        # UPLOAD
        # ----------------------------------------------------

        if path == "/upload":

            self.handle_upload()

            return


        # ----------------------------------------------------
        # DELETE
        # ----------------------------------------------------

        if path == "/delete":

            self.handle_delete()

            return


        # ----------------------------------------------------
        # RENAME
        # ----------------------------------------------------

        if path == "/rename":

            self.handle_rename()

            return


        # ----------------------------------------------------
        # CREATE FOLDER
        # ----------------------------------------------------

        if path == "/mkdir":

            self.handle_mkdir()

            return


        self.send_error(404)


    # ========================================================
    # DIRECTORY LISTING
    # ========================================================

    def show_directory(self, directory, url_path):

        entries = []

        try:
            names = sorted(
                os.listdir(directory),
                key=lambda x: (
                    not os.path.isdir(
                        os.path.join(directory, x)
                    ),
                    x.lower()
                )
            )

        except PermissionError:

            self.send_error(403)

            return


        # ----------------------------------------------------
        # BREADCRUMB
        # ----------------------------------------------------

        breadcrumb = '<a href="/">🏠 Root</a>'

        parts = [
            p for p in url_path.split("/")
            if p
        ]

        current = ""

        for part in parts:

            current += "/" + part

            breadcrumb += (
                ' / '
                f'<a href="{urllib.parse.quote(current)}">'
                f'{html.escape(part)}'
                '</a>'
            )


        # ----------------------------------------------------
        # FILE TABLE
        # ----------------------------------------------------

        rows = []

        if url_path != "/":

            parent = os.path.dirname(
                url_path.rstrip("/")
            )

            if parent == "":
                parent = "/"

            rows.append(
                f"""
                <tr>
                    <td>📁</td>
                    <td>
                        <a href="{parent}">
                            ..
                        </a>
                    </td>
                    <td></td>
                    <td></td>
                </tr>
                """
            )


        for name in names:

            full = os.path.join(
                directory,
                name
            )

            relative = (
                url_path.rstrip("/")
                + "/"
                + name
            )

            relative_url = urllib.parse.quote(
                relative,
                safe="/"
            )

            escaped_name = html.escape(name)


            # DIRECTORY

            if os.path.isdir(full):

                rows.append(
                    f"""
                    <tr>
                        <td>📁</td>

                        <td>
                            <a href="{relative_url}">
                                {escaped_name}
                            </a>
                        </td>

                        <td>Folder</td>

                        <td>
                            <form method="POST"
                                  action="/delete"
                                  style="display:inline">

                                <input type="hidden"
                                       name="path"
                                       value="{html.escape(relative)}">

                                <button type="submit">
                                    🗑️ Xóa
                                </button>

                            </form>

                            <form method="POST"
                                  action="/rename"
                                  style="display:inline">

                                <input type="hidden"
                                       name="path"
                                       value="{html.escape(relative)}">

                                <input type="text"
                                       name="new_name"
                                       placeholder="Tên mới"
                                       required>

                                <button type="submit">
                                    ✏️
                                </button>

                            </form>
                        </td>
                    </tr>
                    """
                )

            # FILE

            else:

                size = os.path.getsize(full)

                size_mb = size / (1024 * 1024)

                rows.append(
                    f"""
                    <tr>

                        <td>📄</td>

                        <td>
                            <a href="{relative_url}">
                                {escaped_name}
                            </a>
                        </td>

                        <td>
                            {size_mb:.2f} MB
                        </td>

                        <td>

                            <form method="POST"
                                  action="/delete"
                                  style="display:inline">

                                <input type="hidden"
                                       name="path"
                                       value="{html.escape(relative)}">

                                <button type="submit">
                                    🗑️ Xóa
                                </button>

                            </form>


                            <form method="POST"
                                  action="/rename"
                                  style="display:inline">

                                <input type="hidden"
                                       name="path"
                                       value="{html.escape(relative)}">

                                <input type="text"
                                       name="new_name"
                                       placeholder="Tên mới"
                                       required>

                                <button type="submit">
                                    ✏️
                                </button>

                            </form>

                        </td>

                    </tr>
                    """
                )


        # ----------------------------------------------------
        # UPLOAD FORM
        # ----------------------------------------------------

        content = f"""

<h1>☁️ Private Cloud</h1>

<p>
    {breadcrumb}
</p>


<div class="upload">

<h3>⬆️ Upload file</h3>

<form method="POST"
      action="/upload"
      enctype="multipart/form-data">

<input type="file"
       name="file"
       required>

<br>

<input type="hidden"
       name="directory"
       value="{html.escape(url_path)}">

<button type="submit">
    Upload
</button>

</form>

</div>


<div class="upload">

<h3>📁 Tạo thư mục</h3>

<form method="POST"
      action="/mkdir">

<input type="text"
       name="directory"
       placeholder="Tên thư mục"
       required>

<input type="hidden"
       name="parent"
       value="{html.escape(url_path)}">

<button type="submit">
    Tạo
</button>

</form>

</div>


<table>

<thead>

<tr>

<th></th>
<th>Tên</th>
<th>Kích thước</th>
<th>Thao tác</th>

</tr>

</thead>

<tbody>

{''.join(rows)}

</tbody>

</table>

"""

        response = page_template(
            "Private Cloud",
            content
        ).encode("utf-8")


        self.send_response(200)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(response))
        )

        self.end_headers()

        self.wfile.write(response)


    # ========================================================
    # DOWNLOAD
    # ========================================================

    def send_file(self, path):

        try:

            size = os.path.getsize(path)

            filename = os.path.basename(path)

            self.send_response(200)

            self.send_header(
                "Content-Type",
                "application/octet-stream"
            )

            self.send_header(
                "Content-Length",
                str(size)
            )

            self.send_header(
                "Content-Disposition",
                f'attachment; filename="{urllib.parse.quote(filename)}"'
            )

            self.end_headers()


            with open(path, "rb") as f:

                while True:

                    data = f.read(1024 * 1024)

                    if not data:
                        break

                    self.wfile.write(data)


        except Exception as e:

            print(
                f"Lỗi download {path}: {e}"
            )


    # ========================================================
    # UPLOAD
    # ========================================================

    def handle_upload(self):

        content_length = int(
            self.headers.get(
                "Content-Length",
                0
            )
        )


        if content_length > MAX_UPLOAD_SIZE:

            self.send_error(
                413,
                "File quá lớn"
            )

            return


        content_type = self.headers.get(
            "Content-Type",
            ""
        )


        if "multipart/form-data" not in content_type:

            self.send_error(
                400,
                "Invalid upload"
            )

            return


        # ----------------------------------------------------
        # Multipart parser đơn giản
        # ----------------------------------------------------

        boundary = content_type.split(
            "boundary=",
            1
        )[1]

        boundary = boundary.encode()

        body = self.rfile.read(
            content_length
        )


        parts = body.split(
            b"--" + boundary
        )


        filename = None

        file_data = None

        directory = "/"


        for part in parts:

            if b'filename="' not in part:

                continue


            header_end = part.find(
                b"\r\n\r\n"
            )

            if header_end == -1:
                continue


            headers = part[:header_end]

            data = part[
                header_end + 4:
            ]


            # filename

            marker = b'filename="'

            start = headers.find(marker)

            if start != -1:

                start += len(marker)

                end = headers.find(
                    b'"',
                    start
                )

                filename = headers[
                    start:end
                ].decode(
                    "utf-8",
                    errors="ignore"
                )


            # Remove multipart ending

            if data.endswith(b"\r\n"):

                data = data[:-2]


            file_data = data

            break


        if not filename or file_data is None:

            self.send_error(
                400,
                "Không tìm thấy file"
            )

            return


        filename = os.path.basename(
            filename
        )


        try:

            directory = urllib.parse.unquote(
                self.headers.get(
                    "X-Upload-Directory",
                    "/"
                )
            )

            target_dir = safe_path(
                directory
            )


        except Exception:

            target_dir = ROOT


        if not os.path.isdir(target_dir):

            self.send_error(
                400,
                "Directory không tồn tại"
            )

            return


        target = os.path.join(
            target_dir,
            filename
        )


        try:

            with open(
                target,
                "wb"
            ) as f:

                f.write(file_data)


        except Exception as e:

            self.send_error(
                500,
                str(e)
            )

            return


        self.redirect(directory)


    # ========================================================
    # DELETE
    # ========================================================

    def handle_delete(self):

        length = int(
            self.headers.get(
                "Content-Length",
                0
            )
        )

        body = self.rfile.read(length)

        data = urllib.parse.parse_qs(
            body.decode()
        )

        path = data.get(
            "path",
            ["/"]
        )[0]


        try:

            target = safe_path(path)

        except PermissionError:

            self.send_error(403)

            return


        if target == ROOT:

            self.send_error(
                403,
                "Không thể xóa root"
            )

            return


        try:

            if os.path.isdir(target):

                shutil.rmtree(target)

            elif os.path.isfile(target):

                os.remove(target)

            else:

                self.send_error(404)

                return


        except Exception as e:

            self.send_error(
                500,
                str(e)
            )

            return


        parent = os.path.dirname(path)

        if not parent:
            parent = "/"


        self.redirect(parent)


    # ========================================================
    # RENAME
    # ========================================================

    def handle_rename(self):

        length = int(
            self.headers.get(
                "Content-Length",
                0
            )
        )

        body = self.rfile.read(length)

        data = urllib.parse.parse_qs(
            body.decode()
        )

        path = data.get(
            "path",
            [""]
        )[0]

        new_name = data.get(
            "new_name",
            [""]
        )[0].strip()


        if not new_name:

            self.send_error(
                400,
                "Tên mới không hợp lệ"
            )

            return


        # Chỉ cho phép tên,
        # không cho phép path traversal

        if (
            "/" in new_name
            or "\\" in new_name
            or new_name in (".", "..")
        ):

            self.send_error(
                400,
                "Tên không hợp lệ"
            )

            return


        try:

            old_path = safe_path(path)

            parent = os.path.dirname(
                old_path
            )

            new_path = safe_path(
                os.path.join(
                    os.path.relpath(
                        parent,
                        ROOT
                    ),
                    new_name
                )
            )


        except Exception:

            self.send_error(403)

            return


        if os.path.exists(new_path):

            self.send_error(
                409,
                "Tên đã tồn tại"
            )

            return


        try:

            os.rename(
                old_path,
                new_path
            )

        except Exception as e:

            self.send_error(
                500,
                str(e)
            )

            return


        self.redirect(
            os.path.dirname(path)
            or "/"
        )


    # ========================================================
    # MKDIR
    # ========================================================

    def handle_mkdir(self):

        length = int(
            self.headers.get(
                "Content-Length",
                0
            )
        )

        body = self.rfile.read(length)

        data = urllib.parse.parse_qs(
            body.decode()
        )

        parent = data.get(
            "parent",
            ["/"]
        )[0]

        name = data.get(
            "directory",
            [""]
        )[0].strip()


        if not name:

            self.send_error(
                400,
                "Tên thư mục không hợp lệ"
            )

            return


        if (
            "/" in name
            or "\\" in name
            or name in (".", "..")
        ):

            self.send_error(
                400,
                "Tên thư mục không hợp lệ"
            )

            return


        try:

            parent_path = safe_path(
                parent
            )

            new_dir = safe_path(
                os.path.join(
                    os.path.relpath(
                        parent_path,
                        ROOT
                    ),
                    name
                )
            )


            os.makedirs(
                new_dir,
                exist_ok=False
            )


        except FileExistsError:

            self.send_error(
                409,
                "Thư mục đã tồn tại"
            )

            return

        except Exception as e:

            self.send_error(
                500,
                str(e)
            )

            return


        self.redirect(parent)


    # ========================================================
    # REDIRECT
    # ========================================================

    def redirect(self, path):

        self.send_response(303)

        self.send_header(
            "Location",
            urllib.parse.quote(
                path,
                safe="/"
            )
        )

        self.end_headers()


# ============================================================
# START
# ============================================================

os.chdir(ROOT)


print()
print("=" * 60)
print("☁️  PRIVATE CLOUD")
print("=" * 60)
print()
print(f"📁 Data directory: {ROOT}")
print(f"🌐 Local server:   http://127.0.0.1:{PORT}")
print()


# ------------------------------------------------------------
# NGROK
# ------------------------------------------------------------

public_url = None

if NGROK_ENABLED:

    public_url = ngrok.connect(
        PORT,
        NGROK_PROTOCOL
    )

    print(
        f"🚀 PUBLIC URL: {public_url.public_url}"
    )
    
print(
    f"👤 Username: {USERNAME}"
)

print(
    f"🔑 Password: {PASSWORD}"
)

print()
print("Nhấn Ctrl+C để dừng.")
print()


# ------------------------------------------------------------
# SERVER
# ------------------------------------------------------------

class ReusableTCPServer(
    socketserver.ThreadingMixIn,
    socketserver.TCPServer
):

    allow_reuse_address = True

    daemon_threads = True


try:

    with ReusableTCPServer(
        (HOST, PORT),
        CloudHandler
    ) as httpd:

        httpd.serve_forever()


except KeyboardInterrupt:

    print()
    print("🛑 Đang tắt Cloud...")


finally:

    if NGROK_ENABLED and public_url:

        try:
            ngrok.disconnect(
                public_url.public_url
            )

        except Exception:
            pass

        try:
            ngrok.kill()

        except Exception:
            pass

    print("☁️ Cloud đã tắt.")

