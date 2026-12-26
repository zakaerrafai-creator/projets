# ============================================================================
# ÉTAPE 0 : Imports et configuration du device
# ============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json
import joblib
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torch.cuda.amp import autocast
from transformers import AutoTokenizer, AutoModelForSequenceClassification

from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    classification_report, confusion_matrix, ConfusionMatrixDisplay
)

results_dir = Path("results")
eval_dir = results_dir / "evaluation_finale"
eval_dir.mkdir(parents=True, exist_ok=True)

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
print("Appareil :", device)
print("PyTorch :", torch.__version__)
if torch.cuda.is_available():
    print("GPU :", torch.cuda.get_device_name(0))


# ============================================================================
# ÉTAPE 3 : Chargement du jeu de test
# ============================================================================

test_path = "test-00000-of-00001.parquet"
test_df = pd.read_parquet(test_path)
X_test = test_df['text'].to_numpy()
y_test = test_df['label'].to_numpy()

print("Test :", len(X_test), "exemples")
print("Colonnes :", test_df.columns.tolist())
print("Types :")
print(test_df.dtypes)
print("Valeurs manquantes :")
print(test_df.isnull().sum())


# ============================================================================
# ÉTAPE 4 : Vérification des dimensions et classes
# ============================================================================

n_classes = len(np.unique(y_test))
labels = sorted(np.unique(y_test))
print("Nombre de classes uniques :", n_classes)
print("Labels :", labels)
print("Répartition :")
print(test_df['label'].value_counts().sort_index())


# ============================================================================
# ÉTAPE 5 : Chargement du mapping officiel
# ============================================================================

mapping_path = results_dir / "mapping_labels_intentions.json"
with open(mapping_path, "r", encoding="utf-8") as f:
    mapping = json.load(f)

print("Nombre de labels dans le mapping :", len(mapping))
print("Labels 10, 72, 18, 62 :")
for lbl in ["10", "72", "18", "62"]:
    print("  Label", lbl, "->", mapping[lbl])


# ============================================================================
# ÉTAPE 6 : Chargement du modèle TF-IDF + SVM
# ============================================================================

tfidf_model_path = results_dir / "meilleur_modele_tfidf_svm.joblib"
pipeline = joblib.load(tfidf_model_path)
print("Modèle TF-IDF + SVM chargé :", tfidf_model_path)


# ============================================================================
# ÉTAPE 7 : Prédictions TF-IDF + SVM
# ============================================================================

t0 = time.time()
y_pred_tfidf = pipeline.predict(X_test)
t_inf_tfidf = time.time() - t0

y_pred_tfidf = np.array(y_pred_tfidf)
print("Prédictions TF-IDF + SVM :", len(y_pred_tfidf))
print("Temps d'inférence :", round(t_inf_tfidf, 3), "s")
print("Temps moyen par exemple :", round(t_inf_tfidf / len(X_test) * 1000, 2), "ms")


# ============================================================================
# ÉTAPE 8 : Chargement du modèle DistilBERT et tokenizer
# ============================================================================

model_dir = results_dir / "modele_distilbert"
tokenizer = AutoTokenizer.from_pretrained(model_dir)
model = AutoModelForSequenceClassification.from_pretrained(model_dir)
model.to(device)
model.eval()
print("Modèle DistilBERT chargé :", model_dir)
print("Nombre de paramètres :", sum(p.numel() for p in model.parameters()))


# ============================================================================
# ÉTAPE 9 : Prédictions DistilBERT par batch sur GPU
# ============================================================================

class TestDataset(torch.utils.data.Dataset):
    def __init__(self, texts, tokenizer, max_length):
        self.texts = texts
        self.tokenizer = tokenizer
        self.max_length = max_length
    def __len__(self):
        return len(self.texts)
    def __getitem__(self, idx):
        text = str(self.texts[idx])
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding='max_length',
            max_length=self.max_length,
            return_tensors='pt'
        )
        return {
            'input_ids': encoding['input_ids'].squeeze(0),
            'attention_mask': encoding['attention_mask'].squeeze(0)
        }

batch_size = 8
max_length = 128
test_dataset = TestDataset(X_test, tokenizer, max_length)
test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

all_preds_distilbert = []
t0 = time.time()
model.eval()
with torch.no_grad():
    for batch in test_loader:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        with autocast():
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        logits = outputs.logits
        preds = torch.argmax(logits, dim=-1)
        all_preds_distilbert.extend(preds.cpu().numpy())

t_inf_distilbert = time.time() - t0
y_pred_distilbert = np.array(all_preds_distilbert)
print("Prédictions DistilBERT :", len(y_pred_distilbert))
print("Temps d'inférence :", round(t_inf_distilbert, 3), "s")
print("Temps moyen par exemple :", round(t_inf_distilbert / len(X_test) * 1000, 2), "ms")


# ============================================================================
# ÉTAPE 10 : Calcul des métriques
# ============================================================================

metrics = {}

acc_tfidf = accuracy_score(y_test, y_pred_tfidf)
prec_tfidf = precision_score(y_test, y_pred_tfidf, average='macro', zero_division=0)
rec_tfidf = recall_score(y_test, y_pred_tfidf, average='macro', zero_division=0)
f1_tfidf = f1_score(y_test, y_pred_tfidf, average='macro', zero_division=0)
f1w_tfidf = f1_score(y_test, y_pred_tfidf, average='weighted', zero_division=0)

acc_distilbert = accuracy_score(y_test, y_pred_distilbert)
prec_distilbert = precision_score(y_test, y_pred_distilbert, average='macro', zero_division=0)
rec_distilbert = recall_score(y_test, y_pred_distilbert, average='macro', zero_division=0)
f1_distilbert = f1_score(y_test, y_pred_distilbert, average='macro', zero_division=0)
f1w_distilbert = f1_score(y_test, y_pred_distilbert, average='weighted', zero_division=0)

metrics['tfidf'] = {
    'accuracy': float(acc_tfidf),
    'precision_macro': float(prec_tfidf),
    'recall_macro': float(rec_tfidf),
    'f1_macro': float(f1_tfidf),
    'f1_weighted': float(f1w_tfidf),
    'train_time_s': None,
    'inference_time_s': float(t_inf_tfidf),
    'inference_ms_per_example': float(t_inf_tfidf / len(X_test) * 1000)
}
metrics['distilbert'] = {
    'accuracy': float(acc_distilbert),
    'precision_macro': float(prec_distilbert),
    'recall_macro': float(rec_distilbert),
    'f1_macro': float(f1_distilbert),
    'f1_weighted': float(f1w_distilbert),
    'train_time_s': None,
    'inference_time_s': float(t_inf_distilbert),
    'inference_ms_per_example': float(t_inf_distilbert / len(X_test) * 1000)
}

print("=== TF-IDF + SVM ===")
print("Accuracy       :", round(acc_tfidf, 4))
print("Precision macro:", round(prec_tfidf, 4))
print("Recall macro   :", round(rec_tfidf, 4))
print("F1 macro       :", round(f1_tfidf, 4))
print("F1 weighted    :", round(f1w_tfidf, 4))
print()
print("=== DistilBERT ===")
print("Accuracy       :", round(acc_distilbert, 4))
print("Precision macro:", round(prec_distilbert, 4))
print("Recall macro   :", round(rec_distilbert, 4))
print("F1 macro       :", round(f1_distilbert, 4))
print("F1 weighted    :", round(f1w_distilbert, 4))


# ============================================================================
# ÉTAPE 11 : Comparaison finale
# ============================================================================

comparison_data = [
    {
        'modele': 'TF-IDF + LinearSVC',
        'accuracy': float(acc_tfidf),
        'precision_macro': float(prec_tfidf),
        'recall_macro': float(rec_tfidf),
        'f1_macro': float(f1_tfidf),
        'f1_weighted': float(f1w_tfidf),
        'inference_time_s': float(t_inf_tfidf)
    },
    {
        'modele': 'DistilBERT',
        'accuracy': float(acc_distilbert),
        'precision_macro': float(prec_distilbert),
        'recall_macro': float(rec_distilbert),
        'f1_macro': float(f1_distilbert),
        'f1_weighted': float(f1w_distilbert),
        'inference_time_s': float(t_inf_distilbert)
    }
]
comparison_df = pd.DataFrame(comparison_data)
print(comparison_df.to_string(index=False))

comparison_df.to_csv(eval_dir / "comparaison_finale_test.csv", index=False, encoding='utf-8')
print("Sauvegarde :", eval_dir / "comparaison_finale_test.csv")


# ============================================================================
# ÉTAPE 12 : Analyse par classe et matrices de confusion
# ============================================================================

from sklearn.metrics import precision_recall_fscore_support

# Métriques par classe
labels_list = sorted(np.unique(y_test))

prec_t, rec_t, f1_t, sup_t = precision_recall_fscore_support(
    y_test, y_pred_tfidf, average=None, zero_division=0, labels=labels_list
)
prec_d, rec_d, f1_d, sup_d = precision_recall_fscore_support(
    y_test, y_pred_distilbert, average=None, zero_division=0, labels=labels_list
)

per_class_rows = []
for i, lbl in enumerate(labels_list):
    intent_name = mapping.get(str(lbl), 'inconnu')
    per_class_rows.append({
        'label': int(lbl),
        'intent_name': intent_name,
        'precision_tfidf': float(prec_t[i]),
        'recall_tfidf': float(rec_t[i]),
        'f1_tfidf': float(f1_t[i]),
        'precision_distilbert': float(prec_d[i]),
        'recall_distilbert': float(rec_d[i]),
        'f1_distilbert': float(f1_d[i])
    })

per_class_df = pd.DataFrame(per_class_rows)
per_class_df.to_csv(eval_dir / "metriques_par_classe_test.csv", index=False, encoding='utf-8')
print("Sauvegarde :", eval_dir / "metriques_par_classe_test.csv")

# Classification reports
report_tfidf = classification_report(y_test, y_pred_tfidf, zero_division=0)
report_distilbert = classification_report(y_test, y_pred_distilbert, zero_division=0)

with open(eval_dir / "classification_report_tfidf.txt", "w", encoding="utf-8") as f:
    f.write(report_tfidf)
with open(eval_dir / "classification_report_distilbert.txt", "w", encoding="utf-8") as f:
    f.write(report_distilbert)
print("Sauvegarde :", eval_dir / "classification_report_tfidf.txt")
print("Sauvegarde :", eval_dir / "classification_report_distilbert.txt")

# Matrices de confusion
cm_tfidf = confusion_matrix(y_test, y_pred_tfidf, labels=labels_list)
cm_distilbert = confusion_matrix(y_test, y_pred_distilbert, labels=labels_list)

fig, ax = plt.subplots(figsize=(22, 18))
disp = ConfusionMatrixDisplay(confusion_matrix=cm_tfidf, display_labels=labels_list)
disp.plot(ax=ax, cmap='Blues', values_format='d', xticks_rotation=90)
ax.set_title("Matrice de confusion - TF-IDF + SVM (test)")
plt.tight_layout()
plt.savefig(eval_dir / "matrice_confusion_tfidf.png", dpi=150)
plt.close()

fig, ax = plt.subplots(figsize=(22, 18))
disp = ConfusionMatrixDisplay(confusion_matrix=cm_distilbert, display_labels=labels_list)
disp.plot(ax=ax, cmap='Blues', values_format='d', xticks_rotation=90)
ax.set_title("Matrice de confusion - DistilBERT (test)")
plt.tight_layout()
plt.savefig(eval_dir / "matrice_confusion_distilbert.png", dpi=150)
plt.close()
print("Matrices de confusion sauvegardées :", eval_dir)


# ============================================================================
# ÉTAPE 13 : Fichier des prédictions
# ============================================================================

intent_names_test = [mapping.get(str(int(lbl)), 'inconnu') for lbl in y_test]
pred_tfidf_names = [mapping.get(str(int(lbl)), 'inconnu') for lbl in y_pred_tfidf]
pred_distilbert_names = [mapping.get(str(int(lbl)), 'inconnu') for lbl in y_pred_distilbert]

predictions_df = pd.DataFrame({
    'text': X_test,
    'label': y_test.astype(int),
    'intent_name': intent_names_test,
    'prediction_tfidf': y_pred_tfidf.astype(int),
    'prediction_distilbert': y_pred_distilbert.astype(int)
})

predictions_df.to_csv(eval_dir / "predictions_test.csv", index=False, encoding='utf-8')
print("Sauvegarde :", eval_dir / "predictions_test.csv")
print("Nombre de prédictions :", len(predictions_df))


# ============================================================================
# ÉTAPE 14 : Métriques globales et conclusion
# ============================================================================

metrics['tfidf']['accuracy'] = float(acc_tfidf)
metrics['tfidf']['precision_macro'] = float(prec_tfidf)
metrics['tfidf']['recall_macro'] = float(rec_tfidf)
metrics['tfidf']['f1_macro'] = float(f1_tfidf)
metrics['tfidf']['f1_weighted'] = float(f1w_tfidf)
metrics['distilbert']['accuracy'] = float(acc_distilbert)
metrics['distilbert']['precision_macro'] = float(prec_distilbert)
metrics['distilbert']['recall_macro'] = float(rec_distilbert)
metrics['distilbert']['f1_macro'] = float(f1_distilbert)
metrics['distilbert']['f1_weighted'] = float(f1w_distilbert)
metrics['tfidf']['n_examples'] = int(len(X_test))
metrics['distilbert']['n_examples'] = int(len(X_test))

with open(eval_dir / "metriques_finales.json", "w", encoding="utf-8") as f:
    json.dump(metrics, f, indent=2, ensure_ascii=False)
print("Sauvegarde :", eval_dir / "metriques_finales.json")

print()
print("=== CONCLUSION ===")
print("TF-IDF + SVM : F1 macro =", round(f1_tfidf, 4))
print("DistilBERT   : F1 macro =", round(f1_distilbert, 4))
print("Évaluation finale terminée sur", len(X_test), "exemples.")

