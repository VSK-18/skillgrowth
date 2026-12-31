from io import BytesIO

from docx import Document


def _upload(client, sample_rirekisho_docx_bytes, name="My Template"):
    files = {
        "file": (
            "template.docx",
            sample_rirekisho_docx_bytes(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    }
    return client.post("/api/rirekisho-templates", data={"name": name}, files=files)


def test_upload_first_template_is_auto_selected(client, sample_rirekisho_docx_bytes):
    resp = _upload(client, sample_rirekisho_docx_bytes)
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "My Template"
    assert body["is_selected"] is True


def test_upload_rejects_non_docx_file(client):
    files = {"file": ("template.txt", b"not a docx", "text/plain")}
    resp = client.post("/api/rirekisho-templates", data={"name": "Bad"}, files=files)
    assert resp.status_code == 400


def test_second_template_is_not_auto_selected(client, sample_rirekisho_docx_bytes):
    _upload(client, sample_rirekisho_docx_bytes, name="First")
    second = _upload(client, sample_rirekisho_docx_bytes, name="Second").json()
    assert second["is_selected"] is False


def test_update_name_and_select(client, sample_rirekisho_docx_bytes):
    first = _upload(client, sample_rirekisho_docx_bytes, name="First").json()
    second = _upload(client, sample_rirekisho_docx_bytes, name="Second").json()

    resp = client.put(f"/api/rirekisho-templates/{second['id']}", json={"name": "Renamed", "is_selected": True})
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Renamed"
    assert body["is_selected"] is True

    templates = {t["id"]: t for t in client.get("/api/rirekisho-templates").json()}
    assert templates[first["id"]]["is_selected"] is False
    assert templates[second["id"]]["is_selected"] is True


def test_update_missing_template_returns_404(client):
    resp = client.put("/api/rirekisho-templates/does-not-exist", json={"name": "x"})
    assert resp.status_code == 404


def test_generate_returns_a_docx_file(client, sample_rirekisho_docx_bytes):
    template = _upload(client, sample_rirekisho_docx_bytes).json()
    client.put("/api/personal-info", json={"name": "Taro Yamada"})

    resp = client.post(f"/api/rirekisho-templates/{template['id']}/generate")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == ("application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    doc = Document(BytesIO(resp.content))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "Taro Yamada" in text


def test_generate_missing_template_returns_404(client):
    resp = client.post("/api/rirekisho-templates/does-not-exist/generate")
    assert resp.status_code == 404


def test_delete_removes_template(client, sample_rirekisho_docx_bytes):
    template = _upload(client, sample_rirekisho_docx_bytes).json()
    resp = client.delete(f"/api/rirekisho-templates/{template['id']}")
    assert resp.status_code == 200
    assert client.get("/api/rirekisho-templates").json() == []


def test_backup_export_includes_file_content(client, sample_rirekisho_docx_bytes):
    _upload(client, sample_rirekisho_docx_bytes)

    body = client.get("/api/backup/export").json()
    assert len(body["rirekisho_templates"]) == 1
    assert body["rirekisho_templates"][0]["file_content_base64"] is not None


def test_backup_import_restores_template(client, sample_rirekisho_docx_bytes):
    _upload(client, sample_rirekisho_docx_bytes, name="Original")
    backup = client.get("/api/backup/export").json()
    client.post("/api/backup/reset-all")

    resp = client.post("/api/backup/import", json=backup)
    assert resp.status_code == 200
    assert resp.json()["rirekisho_templates"] == 1

    restored = client.get("/api/rirekisho-templates").json()
    assert len(restored) == 1
    assert restored[0]["name"] == "Original"
    # is_selected is deliberately never imported (same as resume_templates).
    assert restored[0]["is_selected"] is False


def _all_text(doc) -> str:
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def test_sample_template_is_added_and_selected_when_first(client):
    resp = client.post("/api/rirekisho-templates/sample")

    assert resp.status_code == 200
    templates = client.get("/api/rirekisho-templates").json()
    assert len(templates) == 1
    assert templates[0]["is_selected"] is True


def test_sample_template_generates_with_personal_info_and_history(client):
    template = client.post("/api/rirekisho-templates/sample").json()
    client.put("/api/personal-info", json={"name": "山田 太郎", "email": "sample@sample.com"})
    client.post("/api/profile/employment", json={"company": "Example Corp", "start_date": "2020-04-01"})
    client.post("/api/learning", json={"activity_type": "certification", "title": "基本情報技術者"})

    resp = client.post(f"/api/rirekisho-templates/{template['id']}/generate")

    assert resp.status_code == 200
    text = _all_text(Document(BytesIO(resp.content)))
    assert "履歴書" in text
    assert "山田 太郎" in text
    assert "sample@sample.com" in text
    assert "Example Corp" in text
    assert "基本情報技術者" in text
    assert "{{" not in text  # every tag was filled


def test_generate_with_japanese_template_name_keeps_name_in_header(client, sample_rirekisho_docx_bytes):
    # A non-ASCII name used to crash the download with a 500 (latin-1 header).
    template = _upload(client, sample_rirekisho_docx_bytes, name="自分用 履歴書").json()

    resp = client.post(f"/api/rirekisho-templates/{template['id']}/generate")

    assert resp.status_code == 200
    assert (
        "filename*=UTF-8''rirekisho-%E8%87%AA%E5%88%86%E7%94%A8_%E5%B1%A5%E6%AD%B4%E6%9B%B8.docx"
        in (resp.headers["content-disposition"])
    )


def test_upload_over_limit_is_rejected(client):
    oversized = b"0" * (10 * 1024 * 1024 + 1)
    files = {"file": ("template.docx", oversized, "application/octet-stream")}
    resp = client.post("/api/rirekisho-templates", data={"name": "Big"}, files=files)
    assert resp.status_code == 400
    assert client.get("/api/rirekisho-templates").json() == []
