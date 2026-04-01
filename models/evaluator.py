"""
Model evaluation module for movie genre classification.
Implements evaluation metrics and visualization techniques.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.preprocessing import MultiLabelBinarizer
import warnings
warnings.filterwarnings('ignore')


class ModelEvaluator:
    """
    Evaluate movie genre classification models with various metrics and visualizations.
    Implements accuracy, precision, recall, F1-score, and confusion matrices.
    """
    
    def __init__(self, class_names=None):
        """
        Initialize evaluator.
        
        Args:
            class_names (list): List of class names for labeling
        """
        self.class_names = class_names
    
    def calculate_metrics(self, y_true, y_pred, average='macro'):
        """
        Calculate classification metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            average (str): Average method for multi-class ('macro', 'micro', 'weighted')
            
        Returns:
            dict: Dictionary with metric values
        """
        # Convert to binary format if needed
        if isinstance(y_true[0], (list, tuple)) or isinstance(y_pred[0], (list, tuple)):
            mlb = MultiLabelBinarizer()
            # Fit on union of all labels to ensure consistent columns
            all_labels = list(y_true) + list(y_pred)
            mlb.fit(all_labels)
            y_true_binary = mlb.transform(y_true)
            y_pred_binary = mlb.transform(y_pred)
        else:
            y_true_binary = y_true
            y_pred_binary = y_pred
        
        metrics = {
            'accuracy': accuracy_score(y_true_binary, y_pred_binary),
            'precision': precision_score(y_true_binary, y_pred_binary, average=average, zero_division=0),
            'recall': recall_score(y_true_binary, y_pred_binary, average=average, zero_division=0),
            'f1_score': f1_score(y_true_binary, y_pred_binary, average=average, zero_division=0)
        }
        
        return metrics
    
    def calculate_per_class_metrics(self, y_true, y_pred):
        """
        Calculate per-class metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            
        Returns:
            dict: Dictionary with per-class metrics
        """
        # Convert to binary format if needed
        if isinstance(y_true[0], (list, tuple)) or isinstance(y_pred[0], (list, tuple)):
            mlb = MultiLabelBinarizer()
            # Fit on union of all labels to ensure consistent columns
            all_labels = list(y_true) + list(y_pred)
            mlb.fit(all_labels)
            y_true_binary = mlb.transform(y_true)
            y_pred_binary = mlb.transform(y_pred)
            class_names = mlb.classes_
        else:
            y_true_binary = y_true
            y_pred_binary = y_pred
            class_names = self.class_names if self.class_names else [f"Class_{i}" for i in range(y_true_binary.shape[1])]
        
        per_class_metrics = {}
        
        for i, class_name in enumerate(class_names):
            if y_true_binary.ndim == 1:
                # Single label case
                y_true_class = (y_true_binary == i).astype(int)
                y_pred_class = (y_pred_binary == i).astype(int)
            else:
                # Multi-label case
                y_true_class = y_true_binary[:, i] if i < y_true_binary.shape[1] else np.zeros(len(y_true_binary))
                y_pred_class = y_pred_binary[:, i] if i < y_pred_binary.shape[1] else np.zeros(len(y_pred_binary))
            
            per_class_metrics[class_name] = {
                'precision': precision_score(y_true_class, y_pred_class, zero_division=0),
                'recall': recall_score(y_true_class, y_pred_class, zero_division=0),
                'f1_score': f1_score(y_true_class, y_pred_class, zero_division=0)
            }
        
        return per_class_metrics
    
    def plot_confusion_matrix(self, y_true, y_pred, class_names=None, normalize=False, title="Confusion Matrix"):
        """
        Plot confusion matrix.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            class_names (list): List of class names
            normalize (bool): Whether to normalize confusion matrix
            title (str): Plot title
        """
        # For multi-label, we need to flatten or select a approach
        # Here we'll convert to single label for visualization
        if isinstance(y_true[0], (list, tuple)) or isinstance(y_pred[0], (list, tuple)):
            # Flatten multi-label to single label for visualization (taking first label)
            y_true_single = [labels[0] if labels else 'None' for labels in y_true]
            y_pred_single = [labels[0] if labels else 'None' for labels in y_pred]
            all_classes = sorted(list(set(y_true_single + y_pred_single)))
        else:
            y_true_single = y_true
            y_pred_single = y_pred
            all_classes = sorted(list(set(list(y_true_single) + list(y_pred_single))))
        
        cm = confusion_matrix(y_true_single, y_pred_single, labels=all_classes)
        
        if normalize:
            cm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(cm, annot=True, fmt='.2f' if normalize else 'd', 
                    cmap='Blues', xticklabels=all_classes, yticklabels=all_classes)
        plt.title(title)
        plt.xlabel('Predicted Label')
        plt.ylabel('True Label')
        plt.tight_layout()
        plt.show()
    
    def plot_classification_report(self, y_true, y_pred, class_names=None):
        """
        Plot classification report as heatmap.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            class_names (list): List of class names
        """
        per_class_metrics = self.calculate_per_class_metrics(y_true, y_pred)
        
        # Convert to DataFrame for heatmap
        metrics_df = pd.DataFrame(per_class_metrics).T
        metrics_df = metrics_df[['precision', 'recall', 'f1_score']]
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(metrics_df, annot=True, fmt='.3f', cmap='Blues')
        plt.title('Per-Class Classification Metrics')
        plt.ylabel('Class')
        plt.tight_layout()
        plt.show()
        
        return metrics_df
    
    def plot_model_comparison(self, results):
        """
        Plot model comparison chart.
        
        Args:
            results (dict): Dictionary with model performance results
        """
        models = list(results.keys())
        metrics = ['accuracy', 'precision', 'recall', 'f1_score']
        
        # Extract metric values
        values = {metric: [results[model].get(metric, 0) for model in models] for metric in metrics}
        
        # Create DataFrame
        df = pd.DataFrame(values, index=models)
        
        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))
        df.plot(kind='bar', ax=ax)
        ax.set_title('Model Performance Comparison')
        ax.set_xlabel('Models')
        ax.set_ylabel('Score')
        ax.legend(title='Metrics')
        ax.set_xticklabels(models, rotation=45)
        plt.tight_layout()
        plt.show()
        
        return df


def evaluate_model_performance(y_true, y_pred, class_names=None):
    """
    Evaluate model performance with all metrics.
    
    Args:
        y_true: True labels
        y_pred: Predicted labels
        class_names (list): List of class names
        
    Returns:
        dict: Complete evaluation results
    """
    evaluator = ModelEvaluator(class_names)
    
    # Overall metrics
    overall_metrics = evaluator.calculate_metrics(y_true, y_pred)
    
    # Per-class metrics
    per_class_metrics = evaluator.calculate_per_class_metrics(y_true, y_pred)
    
    return {
        'overall': overall_metrics,
        'per_class': per_class_metrics
    }


def compare_model_results(results):
    """
    Compare and visualize model results.
    
    Args:
        results (dict): Dictionary with model performance results
        
    Returns:
        pandas.DataFrame: Summary of model comparisons
    """
    evaluator = ModelEvaluator()
    return evaluator.plot_model_comparison(results)