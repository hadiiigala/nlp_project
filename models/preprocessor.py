"""
Text preprocessing module for movie genre classification.
Implements NLP preprocessing techniques from Unit 2 of the academic curriculum.
"""

import re
import string
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer, WordNetLemmatizer
from nltk.tag import pos_tag
import pandas as pd
import numpy as np


class TextPreprocessor:
    """
    A comprehensive text preprocessing pipeline for movie descriptions.
    Implements tokenization, stemming, lemmatization, stop word removal, and text normalization.
    """
    
    def __init__(self, 
                 lowercase=True,
                 remove_punctuation=True,
                 remove_numbers=True,
                 remove_html=True,
                 custom_stopwords=None):
        """
        Initialize the text preprocessor.
        
        Args:
            lowercase (bool): Whether to convert text to lowercase
            remove_punctuation (bool): Whether to remove punctuation
            remove_numbers (bool): Whether to remove numbers
            remove_html (bool): Whether to remove HTML tags
            custom_stopwords (set): Custom stopwords to remove
        """
        self.lowercase = lowercase
        self.remove_punctuation = remove_punctuation
        self.remove_numbers = remove_numbers
        self.remove_html = remove_html
        self.custom_stopwords = custom_stopwords or set()
        
        # Initialize NLTK components
        self.stop_words = set(stopwords.words('english'))
        
        # Remove genre-important words from stopwords
        genre_keywords = {'action', 'fight', 'battle', 'war', 'chase', 'explosion',
                         'horror', 'scary', 'terrifying', 'ghost', 'monster',
                         'comedy', 'funny', 'laugh', 'humor', 'joke',
                         'drama', 'emotional', 'serious', 'intense',
                         'romance', 'love', 'romantic', 'relationship',
                         'thriller', 'suspense', 'mystery', 'detective',
                         'scifi', 'science', 'space', 'alien', 'future', 'robot'}
        self.stop_words = self.stop_words - genre_keywords
        self.stop_words.update(self.custom_stopwords)
        
        self.stemmer = PorterStemmer()
        self.lemmatizer = WordNetLemmatizer()
    
    def clean_html(self, text):
        """
        Remove HTML tags from text.
        
        Args:
            text (str): Input text
            
        Returns:
            str: Text with HTML tags removed
        """
        if self.remove_html:
            return re.sub(r'<.*?>', '', text)
        return text
    
    def normalize_text(self, text):
        """
        Normalize text by applying various transformations.
        
        Args:
            text (str): Input text
            
        Returns:
            str: Normalized text
        """
        # Remove HTML tags
        text = self.clean_html(text)
        
        # Convert to lowercase
        if self.lowercase:
            text = text.lower()
        
        # Remove punctuation
        if self.remove_punctuation:
            text = text.translate(str.maketrans('', '', string.punctuation))
        
        # Remove numbers
        if self.remove_numbers:
            text = re.sub(r'\d+', '', text)
        
        return text
    
    def tokenize(self, text):
        """
        Tokenize text into sentences and words.
        
        Args:
            text (str): Input text
            
        Returns:
            tuple: (sentences, words) - lists of sentences and words
        """
        sentences = sent_tokenize(text)
        words = word_tokenize(text)
        return sentences, words
    
    def remove_stopwords(self, tokens):
        """
        Remove stopwords from token list.
        
        Args:
            tokens (list): List of tokens
            
        Returns:
            list: Tokens with stopwords removed
        """
        return [token for token in tokens if token.lower() not in self.stop_words]
    
    def stem_tokens(self, tokens):
        """
        Apply stemming to tokens.
        
        Args:
            tokens (list): List of tokens
            
        Returns:
            list: Stemmed tokens
        """
        return [self.stemmer.stem(token) for token in tokens]
    
    def lemmatize_tokens(self, tokens):
        """
        Apply lemmatization to tokens.
        
        Args:
            tokens (list): List of tokens
            
        Returns:
            list: Lemmatized tokens
        """
        # Get POS tags for better lemmatization
        pos_tags = pos_tag(tokens)
        lemmatized = []
        
        for token, pos in pos_tags:
            # Map POS tag to WordNet POS tag
            wordnet_pos = self.get_wordnet_pos(pos)
            lemmatized.append(self.lemmatizer.lemmatize(token, wordnet_pos))
        
        return lemmatized
    
    def get_wordnet_pos(self, treebank_tag):
        """
        Map POS tag to WordNet POS tag for lemmatization.
        
        Args:
            treebank_tag (str): Treebank POS tag
            
        Returns:
            str: WordNet POS tag
        """
        if treebank_tag.startswith('J'):
            return nltk.corpus.wordnet.ADJ
        elif treebank_tag.startswith('V'):
            return nltk.corpus.wordnet.VERB
        elif treebank_tag.startswith('N'):
            return nltk.corpus.wordnet.NOUN
        elif treebank_tag.startswith('R'):
            return nltk.corpus.wordnet.ADV
        else:
            return nltk.corpus.wordnet.NOUN
    
    def preprocess(self, text, 
                  tokenize=True,
                  remove_stopwords=True,
                  stem=False,
                  lemmatize=False):
        """
        Complete preprocessing pipeline.
        
        Args:
            text (str): Input text
            tokenize (bool): Whether to tokenize
            remove_stopwords (bool): Whether to remove stopwords
            stem (bool): Whether to apply stemming
            lemmatize (bool): Whether to apply lemmatization
            
        Returns:
            list or str: Preprocessed tokens or text
        """
        # Normalize text
        normalized_text = self.normalize_text(text)
        
        if tokenize:
            # Tokenize
            _, tokens = self.tokenize(normalized_text)
            
            # Remove stopwords
            if remove_stopwords:
                tokens = self.remove_stopwords(tokens)
            
            # Apply stemming
            if stem:
                tokens = self.stem_tokens(tokens)
            
            # Apply lemmatization
            if lemmatize:
                tokens = self.lemmatize_tokens(tokens)
            
            return tokens
        else:
            return normalized_text
    
    def preprocess_dataframe(self, df, text_column, 
                           tokenize=True,
                           remove_stopwords=True,
                           stem=False,
                           lemmatize=False):
        """
        Preprocess text column in a DataFrame.
        
        Args:
            df (pandas.DataFrame): Input DataFrame
            text_column (str): Name of text column to preprocess
            tokenize (bool): Whether to tokenize
            remove_stopwords (bool): Whether to remove stopwords
            stem (bool): Whether to apply stemming
            lemmatize (bool): Whether to apply lemmatization
            
        Returns:
            pandas.DataFrame: DataFrame with preprocessed text column
        """
        df_copy = df.copy()
        df_copy[f'{text_column}_preprocessed'] = df_copy[text_column].apply(
            lambda x: self.preprocess(x, tokenize, remove_stopwords, stem, lemmatize)
        )
        return df_copy


def compare_stemming_lemmatization(text):
    """
    Compare stemming and lemmatization results for a given text.
    
    Args:
        text (str): Input text
        
    Returns:
        dict: Dictionary with original, stemmed, and lemmatized tokens
    """
    preprocessor = TextPreprocessor()
    
    # Normalize and tokenize
    normalized_text = preprocessor.normalize_text(text)
    _, tokens = preprocessor.tokenize(normalized_text)
    tokens = preprocessor.remove_stopwords(tokens)
    
    # Apply stemming
    stemmed = preprocessor.stem_tokens(tokens)
    
    # Apply lemmatization
    lemmatized = preprocessor.lemmatize_tokens(tokens)
    
    return {
        'original': tokens,
        'stemmed': stemmed,
        'lemmatized': lemmatized
    }