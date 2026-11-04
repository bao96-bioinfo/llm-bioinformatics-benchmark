"""Format explanatory prose without changing its sentences or scientific content."""
import re


GUIDE = re.compile(
    r'\*\*((?:Read (?:the figure|all three panels)|Panel [A-G]|'
    r'(?:Upper-left|Upper-right|Lower-left|Lower-right|Left|Middle|Right) panel|'
    r'Additional colored matrix)):\*\*\s*'
)


def sentences(text):
    # A decimal point is not followed by whitespace, so scientific values stay intact.
    return re.split(r'(?<=[.!?])\s+(?=(?:\*\*)?[A-Z“])', text.strip())


def bullets(text, indent='', one_sentence=False):
    groups = []
    for sentence in sentences(text):
        if (groups and not one_sentence and
                len((groups[-1] + ' ' + sentence).split()) <= 48):
            groups[-1] += ' ' + sentence
        else:
            groups.append(sentence)
    return '\n\n'.join(indent + '- ' + part for part in groups)


def guide(text):
    pieces = GUIDE.split(text)
    rendered = []
    if pieces[0].strip():
        rendered.append(pieces[0].strip())
    for label, body in zip(pieces[1::2], pieces[2::2]):
        body = body.strip()
        body = body[:1].upper() + body[1:]
        for phrase in ('horizontal axis', 'vertical axis'):
            body = body.replace(phrase, '**' + phrase + '**')
        rendered.append('- **' + label + '**\n\n' +
                        bullets(body, indent='    ', one_sentence=True))
    return '\n\n'.join(rendered)


def format_markdown(text):
    paragraphs = text.strip().split('\n\n')
    study = text.startswith('<a id="study-')
    study_paragraph = 0
    rendered = []
    for paragraph in paragraphs:
        if GUIDE.search(paragraph):
            rendered.append(guide(paragraph))
        elif paragraph.startswith('We applied three separate checks'):
            intro, checks = paragraph.split(' **A:', 1)
            checks = '**A:' + checks
            parts = re.split(r' (?=\*\*[BC]:)', checks)
            rendered.append(intro + '\n\n' + '\n\n'.join('- ' + p for p in parts))
        elif paragraph.startswith('We gave every model two kinds of request.'):
            parts = sentences(paragraph)
            rendered.append(parts[0] + '\n\n' + '\n\n'.join('- ' + p for p in parts[1:3]) +
                            '\n\n' + ' '.join(parts[3:]))
        elif paragraph.startswith('This optional section retains every case'):
            parts = sentences(paragraph)
            rendered.append(parts[0] + '\n\n1. ' + parts[1] + '\n\n2. ' + ' '.join(parts[2:]))
        elif paragraph.startswith(('#', '<a ', '[Original paper]', '1. ')):
            rendered.append(paragraph)
        elif study:
            labels = ['The study and agent task', 'Our investigation', 'Findings and limits']
            label = labels[min(study_paragraph, len(labels)-1)]
            rendered.append('**' + label + '**\n\n' + bullets(paragraph))
            study_paragraph += 1
        elif len(paragraph.split()) > 55:
            rendered.append(bullets(paragraph))
        else:
            rendered.append(paragraph)
    return '\n\n'.join(rendered)
