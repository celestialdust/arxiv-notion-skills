from scripts.fetch_paper_images import extract_ar5iv_image_urls, build_ar5iv_url


def test_build_ar5iv_url():
    assert (
        build_ar5iv_url("2403.12345") == "https://ar5iv.labs.arxiv.org/html/2403.12345"
    )


def test_extract_ar5iv_image_urls_returns_list():
    html = """
    <html><body>
    <figure>
        <img src="/html/2403.12345/extracted/img1.png" alt="Figure 1">
    </figure>
    <figure>
        <img src="/html/2403.12345/extracted/img2.png" alt="Figure 2">
    </figure>
    </body></html>
    """
    urls = extract_ar5iv_image_urls(html, "2403.12345")
    assert len(urls) >= 2
    assert all(url.startswith("https://") for url in urls)
