"""CORS must allow the Tauri WebView origin (desktop packaging)."""


def test_cors_allows_tauri_webview_origin(client):
    res = client.get(
        "/health",
        headers={"Origin": "tauri://localhost"},
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "tauri://localhost"
