"""
Feature extraction module for movie genre classification.
Implements statistical language models (Unit 3) and POS tagging (Unit 4) features.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from collections import Counter
from nltk.tag import pos_tag
from nltk.tokenize import word_tokenize
from nltk.sentiment import SentimentIntensityAnalyzer
import nltk
from utils.nlp_utils import get_ngrams, extract_pos_features, get_sentiment_scores


class FeatureExtractor:
    """
    Extract various features from movie descriptions for genre classification.
    Implements N-gram features, TF-IDF vectorization, and POS tag features.
    """
    
    def __init__(self):
        """Initialize feature extractor with improved parameters."""
        self.tfidf_vectorizer = None
        self.count_vectorizer = None
        self.ngram_range = (1, 3)  # Include trigrams for better context
        self.max_features = 10000  # Increased for better accuracy
    
    def create_tfidf_vectorizer(self, ngram_range=(1, 2), max_features=5000):
        """
        Create TF-IDF vectorizer with specified parameters.
        
        Args:
            ngram_range (tuple): Range of n-grams to extract (min, max)
            max_features (int): Maximum number of features to extract
            
        Returns:
            TfidfVectorizer: Configured TF-IDF vectorizer
        """
        self.tfidf_vectorizer = TfidfVectorizer(
            ngram_range=ngram_range,
            max_features=max_features,
            stop_words='english',
            lowercase=True,
            token_pattern=r'\b[a-zA-Z]{2,}\b',  # Only words with 2+ characters
            sublinear_tf=True,  # Better for handling term frequency
            min_df=1,  # Include rare but important genre-specific terms
            max_df=0.9  # Keep slightly more common words
        )
        return self.tfidf_vectorizer
    
    def create_count_vectorizer(self, ngram_range=(1, 2), max_features=5000):
        """
        Create count vectorizer (bag-of-words) with specified parameters.
        
        Args:
            ngram_range (tuple): Range of n-grams to extract (min, max)
            max_features (int): Maximum number of features to extract
            
        Returns:
            CountVectorizer: Configured count vectorizer
        """
        self.count_vectorizer = CountVectorizer(
            ngram_range=ngram_range,
            max_features=max_features,
            stop_words='english',
            lowercase=True,
            token_pattern=r'\b[a-zA-Z]{2,}\b'
        )
        return self.count_vectorizer
    
    def extract_tfidf_features(self, texts, fit=True):
        """
        Extract TF-IDF features from texts.
        
        Args:
            texts (list): List of texts to transform
            fit (bool): Whether to fit the vectorizer on the data
            
        Returns:
            scipy.sparse matrix: TF-IDF feature matrix
        """
        if fit or self.tfidf_vectorizer is None:
            self.create_tfidf_vectorizer(self.ngram_range, self.max_features)
            return self.tfidf_vectorizer.fit_transform(texts)
        else:
            return self.tfidf_vectorizer.transform(texts)
    
    def extract_count_features(self, texts, fit=True):
        """
        Extract count (bag-of-words) features from texts.
        
        Args:
            texts (list): List of texts to transform
            fit (bool): Whether to fit the vectorizer on the data
            
        Returns:
            scipy.sparse matrix: Count feature matrix
        """
        if fit or self.count_vectorizer is None:
            self.create_count_vectorizer(self.ngram_range, self.max_features)
            return self.count_vectorizer.fit_transform(texts)
        else:
            return self.count_vectorizer.transform(texts)
    
    def extract_ngram_frequencies(self, texts, n=2):
        """
        Extract n-gram frequency distributions.
        
        Args:
            texts (list): List of texts
            n (int): Size of n-grams
            
        Returns:
            Counter: Frequency distribution of n-grams
        """
        all_ngrams = []
        for text in texts:
            tokens = word_tokenize(text.lower())
            ngrams = get_ngrams(tokens, n)
            all_ngrams.extend(ngrams)
        
        return Counter(all_ngrams)
    
    def extract_pos_tag_features(self, texts):
        """
        Extract POS tag distribution features.
        
        Args:
            texts (list): List of texts
            
        Returns:
            list: List of dictionaries with POS tag features
        """
        pos_features = []
        for text in texts:
            features = extract_pos_features(text)
            pos_features.append(features)
        
        return pos_features
    
    def extract_sentiment_features(self, texts):
        """
        Extract sentiment analysis features.
        
        Args:
            texts (list): List of texts
            
        Returns:
            list: List of dictionaries with sentiment scores
        """
        sentiment_features = []
        for text in texts:
            scores = get_sentiment_scores(text)
            sentiment_features.append(scores)
        
        return sentiment_features
    
    def extract_all_features(self, texts, fit=True):
        """
        Extract all available features from texts.
        
        Args:
            texts (list): List of texts
            fit (bool): Whether to fit vectorizers
            
        Returns:
            dict: Dictionary with all extracted features
        """
        features = {}
        
        # TF-IDF features
        tfidf_matrix = self.extract_tfidf_features(texts, fit)
        features['tfidf'] = tfidf_matrix
        
        # Count (bag-of-words) features
        count_matrix = self.extract_count_features(texts, fit)
        features['count'] = count_matrix
        
        # POS tag features
        pos_features = self.extract_pos_tag_features(texts)
        features['pos'] = pos_features
        
        # Sentiment features
        sentiment_features = self.extract_sentiment_features(texts)
        features['sentiment'] = sentiment_features
        
        return features


def compare_ngram_performance(texts, labels, ngram_ranges=[(1, 1), (1, 2), (1, 3)]):
    """
    Compare performance of different n-gram ranges.
    
    Args:
        texts (list): List of texts
        labels (list): List of labels
        ngram_ranges (list): List of n-gram ranges to compare
        
    Returns:
        dict: Performance metrics for each n-gram range
    """
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.model_selection import cross_val_score
    
    results = {}
    
    for ngram_range in ngram_ranges:
        # Create vectorizer for this n-gram range
        vectorizer = TfidfVectorizer(
            ngram_range=ngram_range,
            max_features=5000,
            stop_words='english'
        )
        
        # Extract features
        X = vectorizer.fit_transform(texts)
        
        # Evaluate with cross-validation
        clf = MultinomialNB()
        scores = cross_val_score(clf, X, labels, cv=5, scoring='accuracy')
        
        results[str(ngram_range)] = {
            'mean_accuracy': scores.mean(),
            'std_accuracy': scores.std(),
            'num_features': X.shape[1]
        }
    
    return results


def calculate_frequency_distribution(texts, n=2):
    """
    Calculate frequency distribution of n-grams in texts.
    
    Args:
        texts (list): List of texts
        n (int): Size of n-grams
        
    Returns:
        Counter: Frequency distribution
    """
    extractor = FeatureExtractor()
    return extractor.extract_ngram_frequencies(texts, n)