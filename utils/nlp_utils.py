"""
NLP utility functions for the movie genre classification system.
Implements various NLP concepts from the academic curriculum.
"""

import nltk
from nltk.corpus import stopwords, wordnet
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer, WordNetLemmatizer
from nltk.tag import pos_tag
from nltk.sentiment import SentimentIntensityAnalyzer
from collections import Counter
import re
import string


# Download required NLTK data (run once)
def download_nltk_data():
    """Download required NLTK datasets."""
    nltk_downloads = [
        'punkt',
        'stopwords',
        'wordnet',
        'averaged_perceptron_tagger',
        'vader_lexicon'
    ]
    
    for item in nltk_downloads:
        try:
            nltk.data.find(f'tokenizers/{item}')
        except LookupError:
            nltk.download(item)


def get_wordnet_pos(treebank_tag):
    """
    Map POS tag to first character used by WordNet lemmatizer.
    
    Args:
        treebank_tag (str): POS tag from NLTK tagger
        
    Returns:
        str: WordNet POS tag
    """
    if treebank_tag.startswith('J'):
        return wordnet.ADJ
    elif treebank_tag.startswith('V'):
        return wordnet.VERB
    elif treebank_tag.startswith('N'):
        return wordnet.NOUN
    elif treebank_tag.startswith('R'):
        return wordnet.ADV
    else:
        return wordnet.NOUN


def preprocess_text(text, 
                   lowercase=True, 
                   remove_punctuation=True, 
                   remove_numbers=True,
                   remove_html=True,
                   tokenize=True,
                   remove_stopwords=False,
                   stem=False,
                   lemmatize=False):
    """
    Comprehensive text preprocessing pipeline.
    
    Args:
        text (str): Input text to preprocess
        lowercase (bool): Convert to lowercase
        remove_punctuation (bool): Remove punctuation marks
        remove_numbers (bool): Remove numeric characters
        remove_html (bool): Remove HTML tags
        tokenize (bool): Tokenize into words
        remove_stopwords (bool): Remove stopwords
        stem (bool): Apply stemming
        lemmatize (bool): Apply lemmatization
        
    Returns:
        list or str: Preprocessed tokens or text
    """
    # Convert to string if not already
    text = str(text)
    
    # Remove HTML tags
    if remove_html:
        text = re.sub(r'<.*?>', '', text)
    
    # Convert to lowercase
    if lowercase:
        text = text.lower()
    
    # Remove punctuation
    if remove_punctuation:
        text = text.translate(str.maketrans('', '', string.punctuation))
    
    # Remove numbers
    if remove_numbers:
        text = re.sub(r'\d+', '', text)
    
    # Tokenize
    if tokenize:
        tokens = word_tokenize(text)
        
        # Remove stopwords
        if remove_stopwords:
            stop_words = set(stopwords.words('english'))
            # Add custom stopwords if needed
            custom_stopwords = {'film', 'movie', 'story', 'character', 'plot'}
            stop_words.update(custom_stopwords)
            tokens = [token for token in tokens if token not in stop_words]
        
        # Stemming
        if stem:
            stemmer = PorterStemmer()
            tokens = [stemmer.stem(token) for token in tokens]
        
        # Lemmatization
        if lemmatize:
            lemmatizer = WordNetLemmatizer()
            # Get POS tags for better lemmatization
            pos_tags = pos_tag(tokens)
            tokens = [lemmatizer.lemmatize(token, get_wordnet_pos(pos_tag)) 
                     for token, pos_tag in pos_tags]
        
        return tokens
    else:
        return text


def extract_pos_features(text):
    """
    Extract POS tag features from text.
    
    Args:
        text (str): Input text
        
    Returns:
        dict: Dictionary with POS tag counts and patterns
    """
    # Tokenize and get POS tags
    tokens = word_tokenize(text)
    pos_tags = pos_tag(tokens)
    
    # Count POS tags
    pos_counts = Counter([pos for word, pos in pos_tags])
    
    # Extract specific patterns (e.g., adjective-noun pairs)
    patterns = {
        'adj_noun_pairs': 0,
        'verb_noun_pairs': 0,
        'adverb_verb_pairs': 0
    }
    
    for i in range(len(pos_tags) - 1):
        current_pos = pos_tags[i][1]
        next_pos = pos_tags[i+1][1]
        
        if current_pos.startswith('JJ') and next_pos.startswith('NN'):
            patterns['adj_noun_pairs'] += 1
        elif current_pos.startswith('VB') and next_pos.startswith('NN'):
            patterns['verb_noun_pairs'] += 1
        elif current_pos.startswith('RB') and next_pos.startswith('VB'):
            patterns['adverb_verb_pairs'] += 1
    
    # Combine counts and patterns
    features = dict(pos_counts)
    features.update(patterns)
    
    return features


def get_sentiment_scores(text):
    """
    Get sentiment scores for text using VADER sentiment analyzer.
    
    Args:
        text (str): Input text
        
    Returns:
        dict: Sentiment scores (neg, neu, pos, compound)
    """
    sia = SentimentIntensityAnalyzer()
    return sia.polarity_scores(text)


def get_ngrams(tokens, n=2):
    """
    Generate n-grams from tokens.
    
    Args:
        tokens (list): List of tokens
        n (int): Size of n-grams
        
    Returns:
        list: List of n-grams
    """
    ngrams = []
    for i in range(len(tokens) - n + 1):
        ngrams.append(' '.join(tokens[i:i+n]))
    return ngrams


def get_synonyms(word):
    """
    Get synonyms for a word using WordNet.
    
    Args:
        word (str): Input word
        
    Returns:
        set: Set of synonyms
    """
    synonyms = set()
    for syn in wordnet.synsets(word):
        for lemma in syn.lemmas():
            synonyms.add(lemma.name().lower())
    return synonyms


def get_hypernyms(word):
    """
    Get hypernyms (more general terms) for a word using WordNet.
    
    Args:
        word (str): Input word
        
    Returns:
        set: Set of hypernyms
    """
    hypernyms = set()
    for syn in wordnet.synsets(word):
        for hypernym in syn.hypernyms():
            for lemma in hypernym.lemmas():
                hypernyms.add(lemma.name().lower())
    return hypernyms