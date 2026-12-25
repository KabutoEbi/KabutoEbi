"""Combine the three GitHub Profile Summary Cards into one standalone SVG."""

from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET


SVG = "http://www.w3.org/2000/svg"
API = "https://github-profile-summary-cards.vercel.app/api/cards"
CHART_TAGS = {"svg", "g", "rect", "text", "path", "line", "clipPath"}
ALLOWED_TAGS = {f"{{{SVG}}}{tag}" for tag in CHART_TAGS}
ET.register_namespace("", SVG)


def fetch_card(name, expected_title):
    url = f"{API}/{name}?username=KabutoEbi&theme=tokyonight"
    with urlopen(url, timeout=30) as response:
        card = ET.fromstring(response.read())

    title = card.find(f".//{{{SVG}}}text")
    if title is None or expected_title not in (title.text or ""):
        raise ValueError(f"Unexpected card returned for {name}")

    # Keep only static chart elements and presentation attributes from the API.
    for stylesheet in card.findall(f"{{{SVG}}}style"):
        card.remove(stylesheet)
    for element in card.iter():
        if element.tag not in ALLOWED_TAGS:
            raise ValueError(f"Unexpected SVG element: {element.tag}")
        style = element.attrib.pop("style", "")
        for rule in style.split(";"):
            key, _, value = rule.partition(":")
            if key.strip() in {"font-size", "fill", "stroke-width"}:
                element.set(key.strip(), value.strip())
        for key, value in element.attrib.items():
            external_url = "url(" in value.lower() and not value.startswith("url(#")
            if key.lower().startswith("on") or "href" in key or external_url:
                raise ValueError(f"Unexpected SVG attribute: {key}")
    return card


def main():
    image = ET.Element("svg", width="700", height="414", viewBox="0 0 700 414")
    image.set("font-family", "Segoe UI, Ubuntu, Helvetica Neue, Arial, sans-serif")
    ET.SubElement(image, "title").text = "KabutoEbi · GitHub activity and top languages"
    for name, title, x, y, width, height in [
        ("profile-details", "KabutoEbi", 0, 0, 700, 200),
        ("repos-per-language", "Top Languages by Repo", 0, 212, 344, 202),
        ("most-commit-language", "Top Languages by Commit", 356, 212, 344, 202),
    ]:
        card = fetch_card(name, title)
        card.attrib.update(x=str(x), y=str(y), width=str(width), height=str(height))
        image.append(card)

    ET.indent(image)
    Path("assets/activity.svg").write_text(ET.tostring(image, encoding="unicode") + "\n")


if __name__ == "__main__":
    main()
