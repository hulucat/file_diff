## 文件差异比较工具

这是一个基于 **FastAPI + 前端页面** 的文件差异比较小工具，支持对 **PDF (.pdf)** 和 **Word (.docx)** 两种格式的文件进行内容比对。  
后端使用 PyMuPDF 与 python-docx 提取文本，通过 `difflib` 做行级与词级差异对比；前端以双栏形式高亮展示差异（新增、删除、修改），并支持按“页/段”导航查看。

### 功能简介

- **多格式支持**：支持 `.pdf` 与 `.docx` 文件，且要求两文件格式一致后才能比较。
- **按页/段匹配**：先对整页 / 段落进行内容匹配，找出新增、删除、替换的页面 / 段落。
- **行级对比**：对替换的页面 / 段落再做逐行比较，标记新增、删除、相同行。
- **词级高亮**：对于“修改”的行，进一步进行词级比对，用不同背景色高亮显示具体差异。
- **可视化界面**：前端页面支持上传两个文件、查看对比结果，并通过顶部导航快速跳转到不同差异块。

### 环境依赖

- Python 3.12（建议使用虚拟环境，项目中已包含 `venv` 目录示例）
- 主要依赖：
  - `fastapi`
  - `uvicorn`
  - `PyMuPDF`（包名通常为 `PyMuPDF` 或 `fitz`）
  - `python-docx`

如果你没有使用现有的虚拟环境，可按以下方式安装依赖（示例）：

```bash
python -m venv venv
source venv/bin/activate  # Windows 使用: venv\Scripts\activate
pip install fastapi uvicorn PyMuPDF python-docx
```

> 注：如果你已经在使用项目自带的 `venv`，只需要激活该虚拟环境即可。

### 启动方式

1. **进入项目目录**：

```bash
cd /Users/wangzheng/develop/hbgk/file_diff
```

2. **激活虚拟环境**（如已配置好，可略过安装步骤）：

```bash
source venv/bin/activate  # Windows 使用: venv\Scripts\activate
```

3. **启动 FastAPI 服务**：

```bash
uvicorn main:app --reload
```

默认会在 `http://127.0.0.1:8000/` 启动服务。

### 使用说明

- 浏览器打开 `http://127.0.0.1:8000/`，会加载 `static/index.html` 提供的前端界面。
- 在页面中分别选择：
  - **文件 A**：待比较的第一个文件（`.pdf` 或 `.docx`）
  - **文件 B**：待比较的第二个文件（必须与文件 A 格式一致）
- 点击 **“比较文件”** 按钮后，前端会调用后端的 `/upload_and_compare` 接口：
  - 后端将文件保存到 `uploads/` 目录（文件名会带上随机 UUID，避免冲突）。
  - 对文件内容按页（PDF）或段落（DOCX）提取文本。
  - 使用 `difflib` 做页面/段落匹配，再做行级与词级差异分析。
  - 返回结构化的差异结果 JSON，前端渲染为左右对比视图。

界面中：

- 左侧为 **文件 A**，右侧为 **文件 B**。
- 行背景色含义：
  - 绿色：新增内容（只在 B 中出现）。
  - 红色：删除内容（只在 A 中出现）。
  - 白色：相同或基础背景，若有词级变化，则单词会有内嵌高亮。
- 顶部的 **页/段导航按钮** 可以快速跳转到每个差异块。

### 接口说明（后端）

- `GET /`
  - 返回前端页面 `index.html`。
- `POST /upload_and_compare`
  - 表单字段：`file1`、`file2`（`UploadFile` 类型）。
  - 校验：
    - 仅支持 `.pdf` 与 `.docx`。
    - 两个文件类型必须相同。
  - 返回字段（部分）：
    - `file1_name` / `file2_name`：原始文件名。
    - `file_type`：`pdf` 或 `docx`。
    - `file1_extracted_units` / `file2_extracted_units`：提取到的页数 / 段落数量。
    - `file1_total_lines` / `file2_total_lines`：总行数。
    - `diff_results`：差异结果列表（供前端渲染）。

### 注意事项

- 上传文件会暂存到 `uploads/` 目录，如有隐私或空间考虑，可定期清理该目录，或在代码中增加清理逻辑。
- 若处理大体积 PDF/DOCX 文件，比较过程可能耗时稍长，可通过提升服务器性能或增加异步任务队列进行优化。
- 若部署到生产环境，请在前面增加反向代理（如 Nginx），并根据需要配置 HTTPS 与访问权限控制。


