import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def recommend_jobs(user_skills, all_jobs, top_n=5):
    if not user_skills or not all_jobs:
        return []
        
    job_docs = [job.required_skills for job in all_jobs]
    docs = [user_skills] + job_docs
    
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform(docs)
    except ValueError:
        return []
        
    cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    
    scored_jobs = []
    for i, job in enumerate(all_jobs):
        score = round(cosine_sim[i] * 100, 2)
        scored_jobs.append({'job': job, 'score': score})
        
    scored_jobs = sorted(scored_jobs, key=lambda x: x['score'], reverse=True)
    return scored_jobs[:top_n]

def calculate_skill_gaps(user_skills, required_skills):
    user_set = set([s.strip().lower() for s in user_skills.split(',') if s.strip()])
    req_set = set([s.strip().lower() for s in required_skills.split(',') if s.strip()])
    missing_skills = req_set - user_set
    return list(missing_skills)

def predict_career_path(user_skills, all_jobs):
    """
    Predict possible next job roles based on current skills similarity.
    Returns top 3 job titles that the user is closest to but not fully qualified for yet.
    """
    if not user_skills or not all_jobs:
        return []
        
    job_docs = [job.required_skills for job in all_jobs]
    docs = [user_skills] + job_docs
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform(docs)
    except ValueError:
        return []
    
    cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    scored_paths = []
    for i, job in enumerate(all_jobs):
        score = round(cosine_sim[i] * 100, 2)
        if 30 <= score <= 85:
            scored_paths.append({'title': job.title, 'score': score, 'missing': calculate_skill_gaps(user_skills, job.required_skills)})
            
    scored_paths = sorted(scored_paths, key=lambda x: x['score'], reverse=True)
    
    seen = set()
    unique_paths = []
    for p in scored_paths:
        if p['title'] not in seen:
            seen.add(p['title'])
            unique_paths.append(p)
            
    return unique_paths[:3]

def analyze_profile_quality(user):
    """
    Analyze the user profile and give a completion percentage and suggestions.
    """
    score = 0
    suggestions = []
    
    if user.profile_photo: score += 15
    else: suggestions.append("Add a profile photo to stand out.")
        
    if user.banner_image: score += 10
    else: suggestions.append("Add a cover banner to personalize your profile.")
        
    if user.bio and len(user.bio) > 50: score += 20
    else: suggestions.append("Write a detailed bio (at least 50 characters).")
        
    if user.skills and len(user.skills.split(',')) > 3: score += 20
    else: suggestions.append("Add more than 3 skills.")
        
    if user.experience and len(user.experience) > 20: score += 20
    else: suggestions.append("Detail your professional experience.")
        
    if user.education and len(user.education) > 10: score += 15
    else: suggestions.append("Add your educational background.")
        
    return {
        'score': min(score, 100),
        'suggestions': suggestions
    }

def recommend_connections(current_user, all_users, top_n=5):
    """
    Recommend connections based on shared skills using TF-IDF.
    """
    if not current_user.skills or not all_users:
        return []
        
    other_users = [u for u in all_users if u.id != current_user.id]
    if not other_users:
        return []
        
    user_docs = [u.skills if u.skills else "" for u in other_users]
    docs = [current_user.skills] + user_docs
    
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform(docs)
    except ValueError:
        return []
        
    cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    
    scored_users = []
    for i, u in enumerate(other_users):
        score = round(cosine_sim[i] * 100, 2)
        if score > 0:
            scored_users.append({'user': u, 'score': score})
            
    scored_users = sorted(scored_users, key=lambda x: x['score'], reverse=True)
    return scored_users[:top_n]

def get_industry_trends(all_jobs):
    """
    Simple trend analyzer counting frequency of skills in all job postings.
    """
    if not all_jobs:
        return []
        
    skill_counts = {}
    for job in all_jobs:
        skills = [s.strip().lower() for s in job.required_skills.split(',') if s.strip()]
        for s in skills:
            skill_counts[s] = skill_counts.get(s, 0) + 1
            
    sorted_skills = sorted(skill_counts.items(), key=lambda item: item[1], reverse=True)
    
    return [{'skill': s[0].title(), 'count': s[1]} for s in sorted_skills[:10]]
