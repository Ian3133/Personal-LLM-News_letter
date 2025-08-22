'''
This python page holds the function that we will use to build the newsletter onto a PDF. ideally next steps would be some sort of an email but 
i found this is likley enogh before i start playing with the adding of images. 
'''  
import logging
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle # pdf required imports 
from reportlab.lib.pagesizes import letter

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO) 

STYLE = ParagraphStyle("SmallLead", fontSize=10, leading=12, italic=True) 


def build_pdf(user_full_name: str, week_start: str, week_end: str, sections: list, top_section: dict, filename: str = "newsletter.pdf"):
    """
    Given a name, a week range, list of sections, and an filename, and this function will create a PDF newsletter with the given sections. 

    """
    doc = SimpleDocTemplate(filename, pagesize=letter, rightMargin=36,  leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph(f"The {user_full_name} Newsletter", styles["Title"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Week of {week_start} to {week_end}", styles["Normal"]))
    story.append(Spacer(1, 12))

    for sec in sections:
        story.append(Paragraph(f"<b>{sec.get('title')}</b>", styles["Heading2"]))
        story.append(Spacer(1, 6))

        # here it helps to make it into differnt section paragraphs needs a bit more work and edge catching but the basics of it mostly work fine
        for para in sec.get("summary", "").split("\n\n"):
            if para.strip():
                story.append(Paragraph(para.strip(), styles["Normal"]))
                story.append(Spacer(1, 6))

        # this is just for the headlines for each section 
        for h in sec.get("headlines", [])[:5]:
            story.append(Paragraph(h, STYLE)) # would like to play with this STYLE more and get differnt font and potently sub headings for each paraagraph
            story.append(Spacer(1, 4))
        story.append(Spacer(1, 12))

    doc.build(story)
    logger.info("Saved newsletter to %s", filename)
