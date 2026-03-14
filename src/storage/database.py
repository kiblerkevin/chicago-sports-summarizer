from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

Base = declarative_base()

class Article(Base):
    __tablename__ = 'articles'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), unique=True, nullable=False)
    source = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    published_at = Column(DateTime, nullable=False)
    collected_at = Column(DateTime, default=datetime.utcnow)
    team = Column(String(100))
    embedding = Column(Text)  # JSON serialized vector
    is_duplicate = Column(Boolean, default=False)
    duplicate_of = Column(Integer, ForeignKey('articles.id'), nullable=True)
    
    categories = relationship("ArticleCategory", back_populates="article")

class Topic(Base):
    __tablename__ = 'topics'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    categories = relationship("ArticleCategory", back_populates="topic")

class ArticleCategory(Base):
    __tablename__ = 'article_categories'
    
    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('articles.id'), nullable=False)
    topic_id = Column(Integer, ForeignKey('topics.id'), nullable=False)
    confidence = Column(Float, default=1.0)
    assigned_at = Column(DateTime, default=datetime.utcnow)
    
    article = relationship("Article", back_populates="categories")
    topic = relationship("Topic", back_populates="categories")

class Summary(Base):
    __tablename__ = 'summaries'
    
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    html_content = Column(Text, nullable=False)
    article_count = Column(Integer)
    status = Column(String(50), default='pending')  # pending, approved, rejected, posted
    reviewed_at = Column(DateTime)
    posted_at = Column(DateTime)
    wordpress_post_id = Column(Integer)
    rejection_reason = Column(Text)
    article_urls = Column(Text)  # Comma-separated URLs of articles included in summary
    
    metrics = relationship("QualityMetric", back_populates="summary", uselist=False)

class QualityMetric(Base):
    __tablename__ = 'quality_metrics'
    
    id = Column(Integer, primary_key=True)
    summary_id = Column(Integer, ForeignKey('summaries.id'), nullable=False)
    accuracy_score = Column(Float)
    completeness_score = Column(Float)
    readability_score = Column(Float)
    source_diversity_score = Column(Float)
    overall_score = Column(Float)
    evaluated_at = Column(DateTime, default=datetime.utcnow)
    evaluator_model = Column(String(100))
    
    summary = relationship("Summary", back_populates="metrics")

class Feedback(Base):
    __tablename__ = 'feedback'
    
    id = Column(Integer, primary_key=True)
    summary_id = Column(Integer, ForeignKey('summaries.id'), nullable=False)
    feedback_type = Column(String(50))  # approval, rejection, comment
    feedback_text = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

def get_engine(db_path='data/articles.db'):
    """Create database engine"""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return create_engine(f'sqlite:///{db_path}')

def init_db(db_path='data/articles.db'):
    """Initialize database with all tables"""
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    """Get database session"""
    Session = sessionmaker(bind=engine)
    return Session()
