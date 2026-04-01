"""
Classification module for movie genre prediction.
Implements multiple classifiers for comparison.
"""

import numpy as np
import pandas as pd
from sklearn.naive_bayes import MultinomialNB, BernoulliNB
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.multioutput import MultiOutputClassifier
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.model_selection import cross_val_score
import pickle
import os


class MovieGenreClassifier:
    """
    Movie genre classification system with multiple algorithm support.
    Implements Naive Bayes, Logistic Regression, Random Forest, and SVM classifiers.
    """
    
    def __init__(self):
        """Initialize classifier with default models."""
        self.models = {
            'multinomial_nb': MultinomialNB(),
            'bernoulli_nb': BernoulliNB(),
            'logistic_regression': LogisticRegression(max_iter=1000, random_state=42),
            'random_forest': RandomForestClassifier(n_estimators=100, random_state=42),
            'svm': SVC(probability=True, random_state=42)
        }
        self.best_model = None
        self.best_model_name = None
        self.mlb = MultiLabelBinarizer()
        self.feature_names = None
    
    def prepare_labels(self, labels):
        """
        Prepare labels for multi-label classification.
        
        Args:
            labels (list): List of label strings (comma-separated for multi-label)
            
        Returns:
            numpy.array: Binarized labels
        """
        # Split comma-separated labels and create list of lists
        label_lists = [label.split(',') if isinstance(label, str) else [label] for label in labels]
        # Remove whitespace and filter empty strings
        label_lists = [[g.strip() for g in genres if g.strip()] for genres in label_lists]
        # Binarize labels
        return self.mlb.fit_transform(label_lists)
    
    def train_model(self, X, y, model_name):
        """
        Train a specific model.
        
        Args:
            X: Feature matrix
            y: Labels
            model_name (str): Name of model to train
            
        Returns:
            Trained model
        """
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not supported. Available models: {list(self.models.keys())}")
        
        model = self.models[model_name]
        
        # For multi-output classification
        if len(y.shape) > 1 and y.shape[1] > 1:
            model = MultiOutputClassifier(model)
        
        model.fit(X, y)
        return model
    
    def train_all_models(self, X, y):
        """
        Train all available models.
        
        Args:
            X: Feature matrix
            y: Labels
            
        Returns:
            dict: Dictionary of trained models
        """
        trained_models = {}
        
        for name, model in self.models.items():
            try:
                trained_models[name] = self.train_model(X, y, name)
            except Exception as e:
                print(f"Error training {name}: {e}")
                
        return trained_models
    
    def evaluate_model(self, model, X, y, cv=5):
        """
        Evaluate model performance with cross-validation.
        
        Args:
            model: Trained model
            X: Feature matrix
            y: Labels
            cv (int): Number of cross-validation folds
            
        Returns:
            dict: Evaluation metrics
        """
        try:
            # For multi-output, we need to evaluate each output separately
            if hasattr(model, 'estimators_'):
                # MultiOutputClassifier
                scores_list = []
                for i in range(y.shape[1]):
                    y_single = y[:, i]
                    # Only evaluate on non-constant labels
                    if len(np.unique(y_single)) > 1:
                        try:
                            score = cross_val_score(model.estimators_[i], X, y_single, cv=min(cv, 3), scoring='accuracy')
                            scores_list.extend(score.tolist())
                        except Exception:
                            scores_list.append(0.0)
                accuracy = np.mean(scores_list) if scores_list else 0
                accuracy_std = np.std(scores_list) if scores_list else 0
            else:
                # Single output
                try:
                    scores = cross_val_score(model, X, y, cv=min(cv, 3), scoring='accuracy')
                    accuracy = float(scores.mean())
                    accuracy_std = float(scores.std())
                except Exception:
                    accuracy = 0.0
                    accuracy_std = 0.0
                    
            return {
                'accuracy': accuracy,
                'accuracy_std': accuracy_std
            }
        except Exception as e:
            print(f"Evaluation error: {e}")
            return {
                'accuracy': 0.0,
                'accuracy_std': 0.0
            }
    
    def compare_models(self, X, y, cv=5):
        """
        Compare performance of all models.
        
        Args:
            X: Feature matrix
            y: Labels
            cv (int): Number of cross-validation folds
            
        Returns:
            dict: Performance comparison results
        """
        results = {}
        trained_models = self.train_all_models(X, y)
        
        for name, model in trained_models.items():
            try:
                metrics = self.evaluate_model(model, X, y, cv)
                results[name] = metrics
            except Exception as e:
                print(f"Error evaluating {name}: {e}")
                results[name] = {'accuracy': 0, 'accuracy_std': 0}
        
        # Find best model
        if results:
            self.best_model_name = max(results, key=lambda x: results[x]['accuracy'])
            self.best_model = trained_models[self.best_model_name]
            
        return results
    
    def predict(self, X, model_name=None):
        """
        Make predictions using a specific model or the best model.
        
        Args:
            X: Feature matrix
            model_name (str): Name of model to use (None for best model)
            
        Returns:
            numpy.array: Predictions
        """
        if model_name is None:
            model = self.best_model
            model_name = self.best_model_name
        else:
            model = self.models.get(model_name)
            
        if model is None:
            raise ValueError(f"Model {model_name} not found or not trained")
            
        predictions = model.predict(X)
        return self.mlb.inverse_transform(predictions)
    
    def predict_proba(self, X, model_name=None):
        """
        Get prediction probabilities.
        
        Args:
            X: Feature matrix
            model_name (str): Name of model to use (None for best model)
            
        Returns:
            numpy.array: Prediction probabilities
        """
        if model_name is None:
            model = self.best_model
            model_name = self.best_model_name
        else:
            model = self.models.get(model_name)
            
        if model is None:
            raise ValueError(f"Model {model_name} not found or not trained")
            
        # Handle MultiOutputClassifier
        if hasattr(model, 'estimators_'):
            # For MultiOutputClassifier, we need to get probabilities from each estimator
            probas = []
            for estimator in model.estimators_:
                if hasattr(estimator, 'predict_proba'):
                    proba = estimator.predict_proba(X)
                    # If binary classification, take probability of positive class
                    if proba.shape[1] == 2:
                        probas.append(proba[:, 1])
                    else:
                        probas.append(proba)
                else:
                    # If no predict_proba, use decision function or default to 0.5
                    probas.append(np.full((X.shape[0],), 0.5))
            return np.column_stack(probas)
        else:
            if hasattr(model, 'predict_proba'):
                return model.predict_proba(X)
            else:
                return np.full((X.shape[0], len(self.mlb.classes_)), 0.5)
    
    def save_model(self, filepath):
        """
        Save the trained classifier to a file.
        
        Args:
            filepath (str): Path to save the model
        """
        model_data = {
            'models': self.models,
            'best_model': self.best_model,
            'best_model_name': self.best_model_name,
            'mlb': self.mlb,
            'feature_names': self.feature_names
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
    
    def load_model(self, filepath):
        """
        Load a trained classifier from a file.
        
        Args:
            filepath (str): Path to the saved model
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file {filepath} not found")
            
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
            
        self.models = model_data['models']
        self.best_model = model_data['best_model']
        self.best_model_name = model_data['best_model_name']
        self.mlb = model_data['mlb']
        self.feature_names = model_data['feature_names']


def get_model_performance_comparison(X, y):
    """
    Get performance comparison of different classifiers.
    
    Args:
        X: Feature matrix
        y: Labels
        
    Returns:
        dict: Performance comparison results
    """
    classifier = MovieGenreClassifier()
    return classifier.compare_models(X, y)