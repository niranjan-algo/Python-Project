import spacy
from pypdf import PdfReader

# Ensure NLP model is downloaded automatically if missing
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading language model for the spacy POS tagger...")
    from spacy.cli import download
    download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

def extract_text_from_pdf(pdf_path):
    """ Reads text from a local PDF file """
    text = ""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + " "
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_skills(text):
    """
    Extracts potential technical/professional skills from paragraph text.
    For best results, it evaluates tokens against a predefined tech stack reference.
    """
    doc = nlp(text.lower())
    
    # Standard tech industry keyword list
    TECH_SKILLS = {
        'python', 'java', 'c++', 'javascript', 'react', 'node.js', 'nodejs', 'angular', 
        'vue', 'sql', 'nosql', 'mongodb', 'postgresql', 'machine learning', 
        'artificial intelligence', 'ai', 'ml', 'data science', 'pandas', 'numpy', 
        'scikit-learn', 'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'git', 
        'html', 'css', 'bootstrap', 'flask', 'django', 'fastapi', 'spring boot',
        'c#', '.net', 'ruby', 'php', 'swift', 'kotlin', 'data analysis', 'nlp', 
        'deep learning', 'tensorflow', 'pytorch', 'graphql', 'rest api', 'agile'
    }
    
    found_skills = set()
    
    # Check individual words
    for token in doc:
        if token.text in TECH_SKILLS:
            found_skills.add(token.text)
            
    # Check multi-word phrases
    for chunk in doc.noun_chunks:
        chunk_text = chunk.text.strip().lower()
        if chunk_text in TECH_SKILLS:
            found_skills.add(chunk_text)
            
    return list(found_skills)
