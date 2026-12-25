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
    # Individual rounded backgrounds would leave gaps at the chart junctions.
    group = card.find(f"{{{SVG}}}g")
    background = group.find(f"{{{SVG}}}rect") if group is not None else None
    if background is None or background.get("height") != "99%":
        raise ValueError(f"Missing card background for {name}")
    group.remove(background)
    return card, background.attrib["fill"]


def main():
    image = ET.Element("svg", width="700", height="406", viewBox="0 0 700 406")
    image.set("font-family", "Segoe UI, Ubuntu, Helvetica Neue, Arial, sans-serif")
    ET.SubElement(image, "title").text = "KabutoEbi · GitHub activity and top languages"
    background = ET.SubElement(image, "rect", width="100%", height="100%", rx="5")
    for name, title, x, y, width, height in [
        ("profile-details", "KabutoEbi", 0, 0, 700, 200),
        ("repos-per-language", "Top Languages by Repo", 0, 200, 350, 206),
        ("most-commit-language", "Top Languages by Commit", 350, 200, 350, 206),
    ]:
        card, color = fetch_card(name, title)
        if y == 0:
            background.set("fill", color)
        card.attrib.update(x=str(x), y=str(y), width=str(width), height=str(height))
        image.append(card)

    ET.indent(image)
    Path("assets/activity.svg").write_text(ET.tostring(image, encoding="unicode") + "\n")


if __name__ == "__main__":
    main()
