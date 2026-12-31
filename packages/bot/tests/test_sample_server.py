import httpx


def test_the_sample_site_is_served_over_http(sample_site_url: str) -> None:
    page = httpx.get(sample_site_url)

    assert page.status_code == 200
    assert "Sample practice exam" in page.text


def test_the_exam_data_is_served_next_to_the_page(sample_site_url: str) -> None:
    assert httpx.get(f"{sample_site_url}/exams.js").status_code == 200
