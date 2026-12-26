# ============================================================================
# ÉTAPE 0 : Imports et vérification du matériel GPU
# ============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import time
import joblib
import json
import os

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torch.cuda.amp import GradScaler, autocast
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from transformers import get_linear_schedule_with_warmup

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    classification_report, confusion_matrix, ConfusionMatrixDisplay,
    precision_recall_fscore_support
)

# Dossier de résultats
results_dir = Path("results")
results_dir.mkdir(parents=True, exist_ok=True)

# Style graphique
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 11

# ============================================================================
# VERIFICATION MATERIEL GPU
# ============================================================================
device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
print("Appareil :", device)
print("PyTorch :", torch.__version__)
print("CUDA version :", torch.version.cuda)

if torch.cuda.is_available():
    print("Nombre de GPU :", torch.cuda.device_count())
    print("Nom GPU 0 :", torch.cuda.get_device_name(0))
    props = torch.cuda.get_device_properties(0)
    total_mem_mb = props.total_memory / (1024 ** 2)
    print(f"Mémoire totale GPU : {total_mem_mb:.0f} MiB")
    # Mémoire libre avant entraînement
    torch.cuda.empty_cache()
    allocated = torch.cuda.memory_allocated(0) / (1024 ** 2)
    reserved = torch.cuda.memory_reserved(0) / (1024 ** 2)
    print(f"Mémoire allouée actuellement : {allocated:.1f} MiB")
    print(f"Mémoire réservée actuellement : {reserved:.1f} MiB")
    print(f"Mémoire libre estimée : {total_mem_mb - reserved:.1f} MiB")
else:
    print("ATTENTION : Aucun GPU détecté → entraînement sur CPU.")
print("Cœurs CPU :", os.cpu_count())


# ============================================================================
# ÉTAPE 1 : Chargement des données
# ============================================================================

train_path = "train-00000-of-00001.parquet"
test_path  = "test-00000-of-00001.parquet"

train_df = pd.read_parquet(train_path)
test_df  = pd.read_parquet(test_path)  # référence uniquement, non utilisé

X_full = train_df['text'].to_numpy()
y_full = train_df['label'].to_numpy()

print("Train complet :", len(X_full), "exemples")
print("Test (réservé) :", len(test_df), "exemples (non touché)")
print("Nombre de classes uniques :", len(np.unique(y_full)))
print("Labels :", sorted(np.unique(y_full)))

# ============================================================================
# ÉTAPE 2 : Split 80/20 stratifié (identique à l'étape TF-IDF + SVM)
# ============================================================================

X_train, X_val, y_train, y_val = train_test_split(
    X_full, y_full,
    test_size=0.20,
    stratify=y_full,
    random_state=42
)

print()
print("Entraînement :", len(X_train), "exemples")
print("Validation   :", len(X_val), "exemples")
print("Test (réservé) :", len(test_df), "exemples")

train_counts = np.bincount(y_train)
val_counts   = np.bincount(y_val)
print("Répartition train : min=", train_counts.min(), ", max=", train_counts.max())
print("Répartition val   : min=", val_counts.min(), ", max=", val_counts.max())


# ============================================================================
# ÉTAPE 3 : Tokenizer et analyse de longueur
# ============================================================================

model_name = "distilbert-base-uncased"
tokenizer = AutoTokenizer.from_pretrained(model_name)

print("Tokenizer chargé :", model_name)
print("Vocab size :", tokenizer.vocab_size)

# Tokeniser un échantillon pour estimer la longueur
sample_texts = list(X_train[:500])
encoded = tokenizer(sample_texts, truncation=False, padding=False)
lengths = [len(ids) for ids in encoded['input_ids']]

p99 = int(np.percentile(lengths, 99))
p95 = int(np.percentile(lengths, 95))
print()
print("Longueur des tokens (échantillon 500 textes) :")
print("  Min :", min(lengths))
print("  Moyenne :", round(np.mean(lengths), 1))
print("  Médiane :", np.median(lengths))
print("  P95 :", p95)
print("  P99 :", p99)
print("  Max :", max(lengths))

# Choix de max_length
max_length = 128 if p99 <= 128 else 256
print()
print("max_length retenu :", max_length, "(P99 <= 128)" if p99 <= 128 else "(P99 > 128 -> 256)")

# Graphique : distribution des longueurs
plt.figure(figsize=(10, 5))
plt.hist(lengths, bins=30, color='steelblue', edgecolor='black')
plt.axvline(p99, color='red', linestyle='--', label='P99 = ' + str(p99))
plt.axvline(max_length, color='orange', linestyle='--', label='max_length = ' + str(max_length))
plt.xlabel("Nombre de tokens")
plt.ylabel("Effectif")
plt.title("Distribution de la longueur des textes en tokens (échantillon train)")
plt.legend()
plt.tight_layout()
plt.savefig(results_dir / "longueur_tokens.png", dpi=150)
plt.show()


# ============================================================================
# ÉTAPE 4 : Dataset et DataLoader
# ============================================================================

class BankingDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_length):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = str(self.texts[idx])
        label = int(self.labels[idx])
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding='max_length',
            max_length=self.max_length,
            return_tensors='pt'
        )
        return {
            'input_ids': encoding['input_ids'].squeeze(0),
            'attention_mask': encoding['attention_mask'].squeeze(0),
            'labels': torch.tensor(label, dtype=torch.long)
        }

# Batch size adapté à la RTX 4050 (6 Go VRAM)
batch_size = 8
train_dataset = BankingDataset(X_train, y_train, tokenizer, max_length)
val_dataset   = BankingDataset(X_val, y_val, tokenizer, max_length)

train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
val_loader   = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)

print("Train loader :", len(train_loader), "batches (batch_size=", batch_size, ")")
print("Val loader   :", len(val_loader), "batches")
print("Total steps par epoch :", len(train_loader))


# ============================================================================
# ÉTAPE 5 : Modèle
# ============================================================================

num_labels = len(np.unique(y_full))
print("Nombre de labels (sorties du modèle) :", num_labels)

model = AutoModelForSequenceClassification.from_pretrained(
    model_name,
    num_labels=num_labels,
    id2label={str(i): str(i) for i in range(num_labels)},
    label2id={str(i): i for i in range(num_labels)}
)
model.to(device)

n_params = sum(p.numel() for p in model.parameters())
n_trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
print("Paramètres totaux :", f"{n_params:,}")
print("Paramètres entraînables :", f"{n_trainable:,}")
print("Modèle sur device :", next(model.parameters()).device)


# ============================================================================
# ÉTAPE 6 : Estimation du temps par step (test rapide sur GPU)
# ============================================================================

model.train()
optimizer = torch.optim.AdamW(model.parameters(), lr=2e-5, weight_decay=0.01)
criterion = nn.CrossEntropyLoss()
scaler = GradScaler()  # Mixed precision FP16

nb_test_batches = 10
t0 = time.time()
for i, batch in enumerate(train_loader):
    if i >= nb_test_batches:
        break
    input_ids = batch['input_ids'].to(device)
    attention_mask = batch['attention_mask'].to(device)
    labels = batch['labels'].to(device)

    optimizer.zero_grad()
    with autocast():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
        loss = outputs.loss
    scaler.scale(loss).backward()
    scaler.step(optimizer)
    scaler.update()

t_elapsed = time.time() - t0
time_per_batch = t_elapsed / nb_test_batches
total_steps = len(train_loader) * 3  # 3 epochs
estimated_total = time_per_batch * total_steps

print("Temps pour", nb_test_batches, "batches :", round(t_elapsed, 2), "s")
print("Temps par batch :", round(time_per_batch, 3), "s")
print("Total steps (3 epochs) :", total_steps)
print()
print("Temps estimé total (3 epochs, GPU) :", round(estimated_total, 0), "s approx", round(estimated_total/60, 1), "min")

# Mémoire GPU après test
if torch.cuda.is_available():
    allocated = torch.cuda.memory_allocated(0) / (1024 ** 2)
    reserved = torch.cuda.memory_reserved(0) / (1024 ** 2)
    print("Mémoire GPU allouée après test :", round(allocated, 1), "MiB")
    print("Mémoire GPU réservée après test :", round(reserved, 1), "MiB")


# ============================================================================
# ÉTAPE 7 : Entraînement sur GPU
# ============================================================================

epochs = 3
learning_rate = 2e-5
weight_decay = 0.01
gradient_accumulation_steps = 2  # batch effectif simulé = 8 * 2 = 16

# Re-initialiser le modèle et l'optimiseur pour un départ propre
model = AutoModelForSequenceClassification.from_pretrained(
    model_name,
    num_labels=num_labels,
    id2label={str(i): str(i) for i in range(num_labels)},
    label2id={str(i): i for i in range(num_labels)}
)
model.to(device)

optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=weight_decay)
total_steps = (len(train_loader) // gradient_accumulation_steps) * epochs
scheduler = get_linear_schedule_with_warmup(
    optimizer,
    num_warmup_steps=int(0.1 * total_steps),
    num_training_steps=total_steps
)
criterion = nn.CrossEntropyLoss()
scaler = GradScaler()

history = {'train_loss': [], 'val_loss': [], 'val_f1_macro': [], 'val_accuracy': []}
best_f1_macro = -1.0
best_model_state = None

print("Démarrage de l'entraînement :", epochs, "epochs, LR=", learning_rate)
print("Batch size :", batch_size, ", Gradient accumulation :", gradient_accumulation_steps)
print("Batch effectif simulé :", batch_size * gradient_accumulation_steps)
print("Mixed precision : FP16")
print("Appareil :", device)
print("=" * 70)

global_step = 0
t_train_start = time.time()

for epoch in range(epochs):
    model.train()
    train_losses = []
    optimizer.zero_grad()

    for batch_idx, batch in enumerate(train_loader):
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        labels = batch['labels'].to(device)

        with autocast():
            outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            loss = outputs.loss / gradient_accumulation_steps

        scaler.scale(loss).backward()
        train_losses.append(loss.item() * gradient_accumulation_steps)

        if (batch_idx + 1) % gradient_accumulation_steps == 0:
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad()
            scheduler.step()
            global_step += 1

    avg_train_loss = np.mean(train_losses)

    # Évaluation sur validation à chaque epoch
    model.eval()
    val_losses = []
    all_val_preds = []
    all_val_labels = []

    with torch.no_grad():
        for batch in val_loader:
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            labels = batch['labels'].to(device)

            with autocast():
                outputs = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
            val_losses.append(outputs.loss.item())

            logits = outputs.logits
            preds = torch.argmax(logits, dim=-1)
            all_val_preds.extend(preds.cpu().numpy())
            all_val_labels.extend(labels.cpu().numpy())

    avg_val_loss = np.mean(val_losses)
    val_accuracy = accuracy_score(all_val_labels, all_val_preds)
    val_f1_macro = f1_score(all_val_labels, all_val_preds, average='macro', zero_division=0)

    history['train_loss'].append(avg_train_loss)
    history['val_loss'].append(avg_val_loss)
    history['val_f1_macro'].append(val_f1_macro)
    history['val_accuracy'].append(val_accuracy)

    print("Epoch", str(epoch+1) + "/" + str(epochs))
    print("  Train loss :", round(avg_train_loss, 4))
    print("  Val  loss  :", round(avg_val_loss, 4))
    print("  Val  acc   :", round(val_accuracy, 4))
    print("  Val  F1 m  :", round(val_f1_macro, 4))
    print("-" * 70)

    # Sauvegarde du meilleur modèle selon F1 macro
    if val_f1_macro > best_f1_macro:
        best_f1_macro = val_f1_macro
        best_model_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
        print("  Nouveau meilleur modèle (F1 macro =", round(val_f1_macro, 4), ")")

t_train_total = time.time() - t_train_start
print()
print("Temps total d'entraînement :", round(t_train_total, 1), "s approx", round(t_train_total/60, 1), "min")
print("Meilleur F1 macro de validation :", round(best_f1_macro, 4))

# Restaurer le meilleur modèle
model.load_state_dict(best_model_state)
model.to(device)
print("Meilleur modèle restauré.")


# ============================================================================
# ÉTAPE 8 : Évaluation sur la validation
# ============================================================================

model.eval()
all_preds = []
all_labels = []
t_inf_start = time.time()

with torch.no_grad():
    for batch in val_loader:
        input_ids = batch['input_ids'].to(device)
        attention_mask = batch['attention_mask'].to(device)
        labels = batch['labels'].to(device)

        with autocast():
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        logits = outputs.logits
        preds = torch.argmax(logits, dim=-1)

        all_preds.extend(preds.cpu().numpy())
        all_labels.extend(labels.cpu().numpy())

t_inference = time.time() - t_inf_start

all_preds = np.array(all_preds)
all_labels = np.array(all_labels)

acc = accuracy_score(all_labels, all_preds)
prec_macro = precision_score(all_labels, all_preds, average='macro', zero_division=0)
rec_macro = recall_score(all_labels, all_preds, average='macro', zero_division=0)
f1_macro = f1_score(all_labels, all_preds, average='macro', zero_division=0)
f1_weighted = f1_score(all_labels, all_preds, average='weighted', zero_division=0)

print("=== Résultats DistilBERT (validation) ===")
print("Accuracy       :", round(acc, 4))
print("Precision macro:", round(prec_macro, 4))
print("Recall macro   :", round(rec_macro, 4))
print("F1 macro       :", round(f1_macro, 4))
print("F1 weighted    :", round(f1_weighted, 4))
print("Temps d'inférence (validation) :", round(t_inference, 3), "s")
print("Temps moyen par exemple      :", round(t_inference/len(X_val)*1000, 2), "ms")

print()
print("=== Rapport de classification ===")
report = classification_report(all_labels, all_preds, zero_division=0)
print(report)

# Sauvegarde du rapport
with open(results_dir / "classification_report_distilbert.txt", "w", encoding="utf-8") as f:
    f.write(report)
print("Rapport sauvegardé :", results_dir / "classification_report_distilbert.txt")

# Matrice de confusion
labels = sorted(np.unique(y_full))
cm = confusion_matrix(all_labels, all_preds, labels=labels)

fig, ax = plt.subplots(figsize=(22, 18))
disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels)
disp.plot(ax=ax, cmap='Blues', values_format='d', xticks_rotation=90)
ax.set_title("Matrice de confusion - Validation (DistilBERT)")
plt.tight_layout()
plt.savefig(results_dir / "matrice_confusion_distilbert.png", dpi=150)
plt.close()
print("Matrice de confusion sauvegardée :", results_dir / "matrice_confusion_distilbert.png")


# ============================================================================
# ÉTAPE 9 : Métriques par classe et confusions
# ============================================================================

prec_per, rec_per, f1_per, sup_per = precision_recall_fscore_support(
    all_labels, all_preds, average=None, zero_division=0, labels=labels
)

per_class_df = pd.DataFrame({
    'label': labels,
    'precision': prec_per,
    'recall': rec_per,
    'f1': f1_per,
    'support': sup_per
}).sort_values('f1').reset_index(drop=True)

print("=== 10 classes les moins bien reconnues (F1) ===")
print(per_class_df.head(10).to_string(index=False))

print()
print("=== 10 classes les mieux reconnues (F1) ===")
print(per_class_df.tail(10).to_string(index=False))

per_class_df.to_csv(results_dir / "metriques_par_classe_distilbert.csv", index=False, encoding='utf-8')
print()
print("Métriques par classe sauvegardées :", results_dir / "metriques_par_classe_distilbert.csv")

# Graphique : 10 pires classes
plt.figure(figsize=(12, 6))
worst = per_class_df.head(10)
plt.barh(worst['label'].astype(str), worst['f1'], color='tomato')
plt.xlabel("F1-score")
plt.ylabel("Label (classe)")
plt.title("10 classes les moins bien reconnues - DistilBERT (validation)")
plt.tight_layout()
plt.savefig(results_dir / "f1_par_classe_pires_distilbert.png", dpi=150)
plt.close()

# Principales confusions
cm_df = pd.DataFrame(cm, index=labels, columns=labels)
confusions = []
for i in labels:
    for j in labels:
        if i != j and cm_df.loc[i, j] > 0:
            confusions.append({'vrai': int(i), 'predit': int(j), 'effectif': int(cm_df.loc[i, j])})

confusions_df = pd.DataFrame(confusions).sort_values('effectif', ascending=False).reset_index(drop=True)

print()
print("=== 15 confusions les plus fréquentes ===")
print(confusions_df.head(15).to_string(index=False))

confusions_df.to_csv(results_dir / "principales_confusions_distilbert.csv", index=False, encoding='utf-8')
print("Confusions sauvegardées :", results_dir / "principales_confusions_distilbert.csv")


# ============================================================================
# ÉTAPE 10 : Sauvegarde
# ============================================================================

model_dir = results_dir / "modele_distilbert"
model_dir.mkdir(parents=True, exist_ok=True)

model.save_pretrained(model_dir)
tokenizer.save_pretrained(model_dir)

# Sauvegarde des métriques globales
metrics = {
    'accuracy': float(acc),
    'precision_macro': float(prec_macro),
    'recall_macro': float(rec_macro),
    'f1_macro': float(f1_macro),
    'f1_weighted': float(f1_weighted),
    'train_time_s': float(t_train_total),
    'inference_time_s': float(t_inference),
    'inference_ms_per_example': float(t_inference/len(X_val)*1000),
    'epochs': epochs,
    'learning_rate': learning_rate,
    'batch_size': batch_size,
    'gradient_accumulation_steps': gradient_accumulation_steps,
    'effective_batch_size': batch_size * gradient_accumulation_steps,
    'weight_decay': weight_decay,
    'max_length': max_length,
    'device': str(device),
    'mixed_precision': 'FP16',
    'best_val_f1_macro': float(best_f1_macro)
}

with open(results_dir / "metriques_distilbert.json", "w", encoding="utf-8") as f:
    json.dump(metrics, f, indent=2, ensure_ascii=False)

# Sauvegarde de l'historique d'entraînement
history_df = pd.DataFrame(history)
history_df.to_csv(results_dir / "historique_entrainement_distilbert.csv", index=False, encoding='utf-8')

print("Modèle sauvegardé :", model_dir)
print("Tokenizer sauvegardé :", model_dir)
print("Métriques globales :", results_dir / "metriques_distilbert.json")
print("Historique d'entraînement :", results_dir / "historique_entrainement_distilbert.csv")

# Graphique : historique train/val loss et val F1
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

axes[0].plot(range(1, epochs+1), history['train_loss'], marker='o', label='Train loss')
axes[0].plot(range(1, epochs+1), history['val_loss'], marker='s', label='Val loss')
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("Loss")
axes[0].set_title("Évolution de la perte (loss)")
axes[0].legend()

axes[1].plot(range(1, epochs+1), history['val_f1_macro'], marker='o', color='green', label='Val F1 macro')
axes[1].plot(range(1, epochs+1), history['val_accuracy'], marker='s', color='orange', label='Val accuracy')
axes[1].set_xlabel("Epoch")
axes[1].set_ylabel("Score")
axes[1].set_title("Évolution des métriques de validation")
axes[1].legend()

plt.tight_layout()
plt.savefig(results_dir / "historique_entrainement.png", dpi=150)
plt.close()
print("Graphique historique :", results_dir / "historique_entrainement.png")

