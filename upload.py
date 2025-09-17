#!/usr/bin/env python3
"""
简单的局域网文件传输服务器
使用方法：python -m http-server 8888
"""

import os
import socket
from http.server import HTTPServer, BaseHTTPRequestHandler, ThreadingHTTPServer
import cgi
import urllib.parse
from datetime import datetime
import mimetypes


class FileUploadHandler(BaseHTTPRequestHandler):
    """处理文件上传的HTTP请求处理器"""

    def __init__(self, *args, upload_dir="uploads", **kwargs):
        self.upload_dir = upload_dir
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """处理GET请求 - 显示上传页面和文件列表"""
        if self.path == "/":
            self.send_upload_page()
        elif self.path == "/files":
            self.send_file_list()
        elif self.path.startswith("/download/"):
            self.handle_download()
        elif self.path == "/favicon.ico":
            try:
                with open("favicon.ico", "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except FileNotFoundError:
                self.send_error(404, "Favicon not found")
        else:
            self.send_error(404, "Not Found")

    def do_POST(self):
        """处理POST请求 - 文件上传"""
        if self.path == "/upload":
            self.handle_upload()
        else:
            self.send_error(404, "Not Found")

    def send_upload_page(self):
        """发送文件上传页面"""
        html = """
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>局域网文件传输</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #f5f5f5;
                }
                .container {
                    background: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }
                h1 {
                    color: #333;
                    text-align: center;
                    margin-bottom: 30px;
                }
                .upload-area {
                    border: 3px dashed #ddd;
                    border-radius: 10px;
                    padding: 40px;
                    text-align: center;
                    margin-bottom: 20px;
                    transition: border-color 0.3s;
                }
                .upload-area:hover {
                    border-color: #007bff;
                }
                .upload-area.dragover {
                    border-color: #007bff;
                    background-color: #f0f8ff;
                }
                input[type="file"] {
                    display: none;
                }
                .file-input-label {
                    display: inline-block;
                    padding: 12px 24px;
                    background-color: #007bff;
                    color: white;
                    border-radius: 5px;
                    cursor: pointer;
                    transition: background-color 0.3s;
                }
                .file-input-label:hover {
                    background-color: #0056b3;
                }
                .upload-btn {
                    background-color: #28a745;
                    color: white;
                    padding: 12px 24px;
                    border: none;
                    border-radius: 5px;
                    cursor: pointer;
                    font-size: 16px;
                    margin-left: 10px;
                }
                .upload-btn:hover {
                    background-color: #218838;
                }
                .upload-btn:disabled {
                    background-color: #ccc;
                    cursor: not-allowed;
                }
                .progress {
                    width: 100%;
                    height: 20px;
                    background-color: #f0f0f0;
                    border-radius: 10px;
                    overflow: hidden;
                    margin: 10px 0;
                    display: none;
                }
                .progress-bar {
                    height: 100%;
                    background-color: #007bff;
                    width: 0%;
                    transition: width 0.3s;
                }
                .file-list {
                    margin-top: 20px;
                }
                .file-item {
                    background: #f8f9fa;
                    padding: 10px;
                    margin: 5px 0;
                    border-radius: 5px;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                .file-name {
                    font-weight: bold;
                }
                .file-size {
                    color: #666;
                    font-size: 0.9em;
                }
                .message {
                    padding: 10px;
                    margin: 10px 0;
                    border-radius: 5px;
                    text-align: center;
                }
                .success {
                    background-color: #d4edda;
                    color: #155724;
                    border: 1px solid #c3e6cb;
                }
                .error {
                    background-color: #f8d7da;
                    color: #721c24;
                    border: 1px solid #f5c6cb;
                }
                .btn-secondary {
                    background-color: #6c757d;
                    color: white;
                    padding: 8px 16px;
                    text-decoration: none;
                    border-radius: 3px;
                    font-size: 14px;
                }
                .btn-secondary:hover {
                    background-color: #545b62;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📁 局域网文件传输</h1>
                
                <form id="uploadForm" enctype="multipart/form-data">
                    <div class="upload-area" id="uploadArea">
                        <p>🎯 拖拽文件到这里或点击选择文件</p>
                        <label for="fileInput" class="file-input-label">选择文件</label>
                        <input type="file" id="fileInput" name="file" multiple>
                        <button type="submit" class="upload-btn" id="uploadBtn" disabled>上传文件</button>
                    </div>
                    <div class="progress" id="progressContainer">
                        <div class="progress-bar" id="progressBar"></div>
                    </div>
                </form>
                
                <div id="message"></div>
                
                <div class="file-list">
                    <h3>📋 已选择的文件：</h3>
                    <div id="selectedFiles"></div>
                </div>
                
                <div style="text-align: center; margin-top: 20px;">
                    <a href="/files" class="btn-secondary">查看已上传文件</a>
                </div>
            </div>

            <script>
                const fileInput = document.getElementById('fileInput');
                const uploadArea = document.getElementById('uploadArea');
                const uploadBtn = document.getElementById('uploadBtn');
                const selectedFiles = document.getElementById('selectedFiles');
                const uploadForm = document.getElementById('uploadForm');
                const message = document.getElementById('message');
                const progressContainer = document.getElementById('progressContainer');
                const progressBar = document.getElementById('progressBar');
                
                let files = [];

                // 文件选择事件
                fileInput.addEventListener('change', handleFileSelect);
                
                // 拖拽事件
                uploadArea.addEventListener('dragover', (e) => {
                    e.preventDefault();
                    uploadArea.classList.add('dragover');
                });
                
                uploadArea.addEventListener('dragleave', () => {
                    uploadArea.classList.remove('dragover');
                });
                
                uploadArea.addEventListener('drop', (e) => {
                    e.preventDefault();
                    uploadArea.classList.remove('dragover');
                    files = Array.from(e.dataTransfer.files);
                    updateFileList();
                    uploadBtn.disabled = files.length === 0;
                });

                function handleFileSelect(e) {
                    files = Array.from(e.target.files);
                    updateFileList();
                    uploadBtn.disabled = files.length === 0;
                }

                function updateFileList() {
                    selectedFiles.innerHTML = '';
                    files.forEach((file, index) => {
                        const fileItem = document.createElement('div');
                        fileItem.className = 'file-item';
                        fileItem.innerHTML = `
                            <div>
                                <div class="file-name">${file.name}</div>
                                <div class="file-size">${formatFileSize(file.size)}</div>
                            </div>
                            <button type="button" onclick="removeFile(${index})" style="background: #dc3545; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">删除</button>
                        `;
                        selectedFiles.appendChild(fileItem);
                    });
                }

                function removeFile(index) {
                    files.splice(index, 1);
                    updateFileList();
                    uploadBtn.disabled = files.length === 0;
                }

                function formatFileSize(bytes) {
                    if (bytes === 0) return '0 Bytes';
                    const k = 1024;
                    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
                    const i = Math.floor(Math.log(bytes) / Math.log(k));
                    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
                }

                // 表单提交
                uploadForm.addEventListener('submit', async (e) => {
                    e.preventDefault();
                    
                    if (files.length === 0) {
                        showMessage('请选择要上传的文件', 'error');
                        return;
                    }

                    const formData = new FormData();
                    files.forEach(file => {
                        formData.append('files', file);
                    });

                    uploadBtn.disabled = true;
                    progressContainer.style.display = 'block';
                    
                    try {
                        const xhr = new XMLHttpRequest();
                        
                        xhr.upload.addEventListener('progress', (e) => {
                            if (e.lengthComputable) {
                                const percentComplete = (e.loaded / e.total) * 100;
                                progressBar.style.width = percentComplete + '%';
                            }
                        });
                        
                        xhr.onload = function() {
                            progressContainer.style.display = 'none';
                            uploadBtn.disabled = false;
                            
                            if (xhr.status === 200) {
                                showMessage('文件上传成功！', 'success');
                                files = [];
                                updateFileList();
                                fileInput.value = '';
                            } else {
                                showMessage('上传失败：' + xhr.responseText, 'error');
                            }
                        };
                        
                        xhr.onerror = function() {
                            progressContainer.style.display = 'none';
                            uploadBtn.disabled = false;
                            showMessage('上传失败：网络错误', 'error');
                        };
                        
                        xhr.open('POST', '/upload');
                        xhr.send(formData);
                        
                    } catch (error) {
                        progressContainer.style.display = 'none';
                        uploadBtn.disabled = false;
                        showMessage('上传失败：' + error.message, 'error');
                    }
                });

                function showMessage(text, type) {
                    message.innerHTML = `<div class="message ${type}">${text}</div>`;
                    setTimeout(() => {
                        message.innerHTML = '';
                    }, 5000);
                }
            </script>
        </body>
        </html>
        """

        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def send_file_list(self):
        """发送文件列表页面"""
        try:
            files = []
            if os.path.exists(self.upload_dir):
                for filename in os.listdir(self.upload_dir):
                    filepath = os.path.join(self.upload_dir, filename)
                    if os.path.isfile(filepath):
                        stat = os.stat(filepath)
                        files.append(
                            {
                                "name": filename,
                                "size": stat.st_size,
                                "modified": datetime.fromtimestamp(
                                    stat.st_mtime
                                ).strftime("%Y-%m-%d %H:%M:%S"),
                            }
                        )

            files.sort(key=lambda x: x["modified"], reverse=True)

            file_list_html = ""
            for file in files:
                size_str = self.format_file_size(file["size"])
                file_list_html += f"""
                <div class="file-item">
                    <div>
                        <div class="file-name">📄 {file['name']}</div>
                        <div class="file-info">大小: {size_str} | 修改时间: {file['modified']}</div>
                    </div>
                    <a href="/download/{urllib.parse.quote(file['name'])}" class="btn-download">下载</a>
                </div>
                """

            if not file_list_html:
                file_list_html = (
                    "<p style='text-align: center; color: #666;'>暂无文件</p>"
                )

            html = f"""
            <!DOCTYPE html>
            <html lang="zh-CN">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>文件列表 - 局域网文件传输</title>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        max-width: 800px;
                        margin: 0 auto;
                        padding: 20px;
                        background-color: #f5f5f5;
                    }}
                    .container {{
                        background: white;
                        padding: 30px;
                        border-radius: 10px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    }}
                    h1 {{
                        color: #333;
                        text-align: center;
                        margin-bottom: 30px;
                    }}
                    .file-item {{
                        background: #f8f9fa;
                        padding: 15px;
                        margin: 10px 0;
                        border-radius: 8px;
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    }}
                    .file-name {{
                        font-weight: bold;
                        margin-bottom: 5px;
                    }}
                    .file-info {{
                        color: #666;
                        font-size: 0.9em;
                    }}
                    .btn-download {{
                        background-color: #007bff;
                        color: white;
                        padding: 8px 16px;
                        text-decoration: none;
                        border-radius: 5px;
                        font-size: 14px;
                        transition: background-color 0.3s;
                    }}
                    .btn-download:hover {{
                        background-color: #0056b3;
                    }}
                    .btn-back {{
                        background-color: #6c757d;
                        color: white;
                        padding: 10px 20px;
                        text-decoration: none;
                        border-radius: 5px;
                        display: inline-block;
                        margin-bottom: 20px;
                    }}
                    .btn-back:hover {{
                        background-color: #545b62;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <a href="/" class="btn-back">← 返回上传页面</a>
                    <h1>📂 已上传文件列表</h1>
                    <div class="file-list">
                        {file_list_html}
                    </div>
                </div>
            </body>
            </html>
            """

            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))

        except Exception as e:
            self.send_error(500, f"File list error: {str(e)}")

    def handle_download(self):
        """处理文件下载"""
        try:
            # 从URL中提取文件名
            filename = urllib.parse.unquote(self.path[10:])  # 去掉 '/download/' 前缀
            filepath = os.path.join(self.upload_dir, filename)

            # 安全检查：确保文件在上传目录内
            if not os.path.abspath(filepath).startswith(
                os.path.abspath(self.upload_dir)
            ):
                self.send_error(403, "Access Denied")
                return

            if not os.path.exists(filepath):
                self.send_error(404, "File Not Found")
                return

            # 获取文件MIME类型
            mime_type, _ = mimetypes.guess_type(filepath)
            if mime_type is None:
                mime_type = "application/octet-stream"

            # 发送文件
            self.send_response(200)
            self.send_header("Content-type", mime_type)
            # 对文件名进行 RFC 5987 编码
            encoded_filename = urllib.parse.quote(filename)
            content_disposition = f"attachment; filename*=UTF-8''{encoded_filename}"
            self.send_header("Content-Disposition", content_disposition)
            self.send_header("Content-Length", str(os.path.getsize(filepath)))
            self.end_headers()

            with open(filepath, "rb") as f:
                while True:
                    data = f.read(8192)
                    if not data:
                        break
                    self.wfile.write(data)

        except Exception as e:
            self.send_error(500, f"Download error: {str(e)}")

    def handle_upload(self):
        """处理文件上传"""
        try:
            # 确保上传目录存在
            os.makedirs(self.upload_dir, exist_ok=True)

            # 解析multipart表单数据
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": self.headers["Content-Type"],
                },
            )

            uploaded_files = []

            # 处理上传的文件
            if "files" in form:
                files = form["files"]
                if not isinstance(files, list):
                    files = [files]

                for file_item in files:
                    if file_item.filename:
                        # 安全的文件名处理
                        filename = os.path.basename(file_item.filename)
                        filename = self.sanitize_filename(filename)

                        filepath = os.path.join(self.upload_dir, filename)

                        # 如果文件已存在，添加数字后缀
                        counter = 1
                        base_name, ext = os.path.splitext(filename)
                        while os.path.exists(filepath):
                            new_filename = f"{base_name}_{counter}{ext}"
                            filepath = os.path.join(self.upload_dir, new_filename)
                            counter += 1

                        # 保存文件
                        with open(filepath, "wb") as f:
                            f.write(file_item.file.read())

                        uploaded_files.append(os.path.basename(filepath))

            if uploaded_files:
                response = f"成功上传 {len(uploaded_files)} 个文件: {', '.join(uploaded_files)}"
                self.send_response(200)
                self.send_header("Content-type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(response.encode("utf-8"))
            else:
                self.send_error(400, "No files found")

        except Exception as e:
            self.send_error(500, f"Upload error: {str(e)}")

    def sanitize_filename(self, filename):
        """清理文件名，移除危险字符"""
        import re

        # 移除路径分隔符和其他危险字符
        filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
        # 移除控制字符
        filename = "".join(char for char in filename if ord(char) >= 32)
        # 限制长度
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[: 255 - len(ext)] + ext
        return filename or "unnamed_file"

    def format_file_size(self, size):
        """格式化文件大小"""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"

    def log_message(self, format, *args):
        """自定义日志消息"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {format % args}")


def get_local_ip():
    """获取本机局域网IP地址"""
    try:
        # 创建一个UDP套接字连接到外部地址来获取本机IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="局域网文件传输服务器")
    parser.add_argument(
        "--port", "-p", type=int, default=8000, help="服务器端口 (默认: 8000)"
    )
    parser.add_argument(
        "--upload-dir", "-d", default="uploads", help="上传文件保存目录 (默认: uploads)"
    )
    parser.add_argument(
        "--host", default="0.0.0.0", help="服务器绑定地址 (默认: 0.0.0.0)"
    )

    args = parser.parse_args()

    # 创建上传目录
    os.makedirs(args.upload_dir, exist_ok=True)

    # 创建请求处理器，传入上传目录
    def handler_factory(*handler_args, **handler_kwargs):
        return FileUploadHandler(
            *handler_args, upload_dir=args.upload_dir, **handler_kwargs
        )

    # 创建HTTP服务器
    server = ThreadingHTTPServer((args.host, args.port), handler_factory)

    local_ip = get_local_ip()

    print("🚀 局域网文件传输服务器已启动!")
    print(f"📁 文件保存目录: {os.path.abspath(args.upload_dir)}")
    print(f"🌐 本机访问: http://localhost:{args.port}")
    print(f"📱 手机访问: http://{local_ip}:{args.port}")
    print(f"🔗 局域网访问: http://{local_ip}:{args.port}")
    print("=" * 50)
    print("使用说明:")
    print("1. 确保手机和电脑在同一局域网内")
    print("2. 在手机浏览器中输入上面的IP地址")
    print("3. 选择文件并上传")
    print("4. 按 Ctrl+C 停止服务器")
    print("=" * 50)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
        server.shutdown()


if __name__ == "__main__":
    main()
