import math
from datetime import datetime
from ai_engine import cosine_similarity, TfidfVectorizer

def get_feed_posts(current_user, all_posts):
    """
    Ranks feed posts based on recency, likes, and relevance to the user's skills.
    Relevance is calculated by comparing user's skills to the post's content.
    """
    if not all_posts:
        return []
        
    user_skills = current_user.skills if current_user.skills else "general"
    
    # Calculate similarity scores if there are skills
    post_docs = [p.content for p in all_posts]
    docs = [user_skills] + post_docs
    
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform(docs)
        cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    except ValueError:
        cosine_sim = [0] * len(all_posts)

    ranked_posts = []
    now = datetime.utcnow()
    
    for i, post in enumerate(all_posts):
        # Base relevance from AI TF-IDF
        relevance_score = cosine_sim[i] * 50  # 0 to 50 points
        
        # Recency score (decay over hours)
        hours_old = (now - post.timestamp).total_seconds() / 3600
        # Give up to 30 points for recency, decaying rapidly
        recency_score = 30 * math.exp(-0.1 * hours_old)
        
        # Popularity score based on likes (up to 20 points)
        popularity_score = min(post.likes_count * 2, 20)
        
        total_score = relevance_score + recency_score + popularity_score
        
        ranked_posts.append({
            'post': post,
            'score': total_score
        })
        
    # Sort descending by score
    ranked_posts.sort(key=lambda x: x['score'], reverse=True)
    return [rp['post'] for rp in ranked_posts]
