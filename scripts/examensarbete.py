# %% [markdown]
# ## 0. Introduktion

# %% [markdown]
# Detta projekt utvecklar en AI‑baserad detektor för säkerhet på byggarbetsplatser, industrier och fabriker, med fokus på att identifiera personlig skyddsutrustning (PPE) såsom hjälm, väst, skyddsskor och andra säkerhetsrelaterade objekt. Målet är att skapa ett komplett, reproducerbart och skalbart system som kan användas för att förbättra säkerheten i olika industriella miljöer.
# 
# Arbetet följer en end‑to‑end‑pipeline, där rådata från flera källor samlas in, rensas, konverteras, analyseras och används för att träna en YOLO‑baserad detektionsmodell. Projektet inkluderar även testning på bilder och video, samt ett tracking‑system för realtidsövervakning.

# %% [markdown]
# Notebooken är uppbyggd i tydliga steg som motsvarar hela utvecklingsprocessen:
# 
# . Importera bibliotek
# 
# . Ladda rådata
# 
# . Rensa dataset
# 
# . Konvertera till YOLO‑format
# 
# . Mappa klasser
# 
# . Räkna annotationer
# 
# . Träna modellen
# 
# . Testa på bilder
# 
# . Testa på video
# 
# . Tracking (ByteTrack/DeepSORT)
# 
# . Exportera statistik
# 
# Målet är att leverera en robust, dokumenterad och praktiskt användbar PPE‑detektor, anpassad för både byggarbetsplatser och industriella miljöer.

# %% [markdown]
# # DEL I

# %% [markdown]
# ## 1. Impotera bibliotek

# %% [markdown]
# I detta steg tar vi in de bibliotek som behövs för projektet.
# 
# . YOLO används för att ladda modellen och göra objektigenkänning.
# 
# . OpenCV (cv2) används för att läsa bilder och video.
# 
# . NumPy hjälper till med beräkningar och hantering av arrayer.
# 
# . Pandas används för att spara och analysera resultat i tabeller.
# 
# . datetime används för att skapa tidsstämplar när vi sparar resultat.
# 
# Dessa bibliotek behövs för att projektet ska fungera från början till slut.

# %%
# ---------------------------------------------------------
# 1. IMPORTER
# ---------------------------------------------------------
from ultralytics import YOLO
import cv2
import numpy as np
import pandas as pd
import datetime


# %% [markdown]
# ## 2. Ladda raw-dataset

# %% [markdown]
# I detta steg läser vi in de ursprungliga datasetmapparna från `data/raw/`.
# Syftet är att samla alla filer som ska rensas, konverteras och förberedas för YOLO‑träning.
# Här kontrollerar vi även att filstrukturen är korrekt och att alla dataset är tillgängliga.
# 
# Vi importerar även `os`, som är en Python‑modul för att arbeta med filer och mappar.
# 

# %%
import os

raw_path = "../data/raw"

# Load all raw datasets
dataset1 = os.listdir(os.path.join(raw_path, "dataset1"))
dataset2 = os.listdir(os.path.join(raw_path, "dataset2"))
dataset3 = os.listdir(os.path.join(raw_path, "dataset3"))

# Print datasets sizes
print(f"Dataset 1 size: {len(dataset1)}")
print(f"Dataset 2 size: {len(dataset2)}")   
print(f"Dataset 3 size: {len(dataset3)}")

# %% [markdown]
# ## 3. Ladda raw-dataset

# %% [markdown]
# I detta steg kontrollerar vi att alla bilder i data/raw/ är giltiga och går att öppna.
# Syftet är att ta bort korrupta, tomma eller felaktiga bildfiler innan vi fortsätter med konvertering och annotering.
# Vi använder PIL för att verifiera varje bild.
# os importeras inte här eftersom det redan gjordes i ett tidigare steg.

# %%
from PIL import Image

raw_path = "../data/raw"

# Loop through all datasets folders
for folder in ["dataset1", "dataset2", "dataset3"]:
    folder_path = os.path.join(raw_path, folder)

    # Loop through all files inside the folder
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)

        try:
            # Try to open the file as an image
            img = Image.open(file_path)
            img.verify()
        except:
            # Remove the file if it is corrupted or unreadable
            os.remove(file_path)

# Count the number of files in each dataset after cleaning
for folder in ["dataset1", "dataset2", "dataset3"]:
    folder_path = os.path.join(raw_path, folder)
    remaining = len(os.listdir(folder_path))
    print(f"Dataset {folder} size after cleaning: {remaining}")

# %% [markdown]
# ## 4. Konvertera dataset2-xml till YOLO-format med master-ID

# %% [markdown]
# I detta steg konverteras dataset2 från XML‑format till YOLO‑format. Endast dataset2 innehåller XML‑annotationsfiler, därför behandlas det separat. Varje objekt omvandlas till normaliserade YOLO‑koordinater och tilldelas direkt sitt korrekta master‑klass‑ID. 

# %%
import xml.etree.ElementTree as ET

raw_ann_path = "../data/raw/annotations"
yolo_output_path = "../data/pre_split/labels"

# Lista över master-klasser i rätt ordning
master_classes = [
    "helmet", "vest", "gloves", "goggles", "mask",
    "ear_protection", "safety_shoes", "overall",
    "head", "face", "ear", "hands", "foot",
    "person", "machine", "vehicle", "safety_cone"
]

# Mappning från XML-klasser → master-klasser
xml_to_master = {
    "helmet": "helmet",
    "safety-vest": "vest",
    "gloves": "gloves",
    "glasses": "goggles",
    "face-mask-medical": "mask",
    "ear-mufs": "ear_protection",
    "shoes": "safety_shoes",
    "safety-suit": "overall",
    "medical-suit": "overall",
    "head": "head",
    "face": "face",
    "ear": "ear",
    "hands": "hands",
    "foot": "foot",
    "person": "person",
    "tools": "machine",
    "face-guard": "goggles"
}

# Skapa output-mapp om den inte finns
os.makedirs(yolo_output_path, exist_ok=True)

# Loopar genom alla XML-filer
for xml_file in os.listdir(raw_ann_path):

    # Hoppa över filer som inte är XML
    if not xml_file.endswith(".xml"):
        continue

    # Läs XML-filen
    xml_path = os.path.join(raw_ann_path, xml_file)
    tree = ET.parse(xml_path)
    root = tree.getroot()

    # Hämta bildens dimensioner
    size = root.find("size")
    img_w = float(size.find("width").text)
    img_h = float(size.find("height").text)

    # Skapa motsvarande YOLO-txt-fil
    txt_file = xml_file.replace(".xml", ".txt")
    txt_path = os.path.join(yolo_output_path, txt_file)

    # Öppna YOLO-filen för skrivning
    with open(txt_path, "w") as out:

        # Loopar genom alla objekt i bilden
        for obj in root.findall("object"):

            # Hämta klassnamn från XML
            xml_cls = obj.find("name").text

            # Mappa XML-klass → master-klass
            master_cls = xml_to_master.get(xml_cls)
            if master_cls is None:
                continue

            # Hämta master-klass-ID
            cls_id = master_classes.index(master_cls)

            # Hämta bounding box
            bbox = obj.find("bndbox")
            xmin = float(bbox.find("xmin").text)
            ymin = float(bbox.find("ymin").text)
            xmax = float(bbox.find("xmax").text)
            ymax = float(bbox.find("ymax").text)

            # Konvertera till YOLO-format
            x_center = (xmin + xmax) / 2 / img_w
            y_center = (ymin + ymax) / 2 / img_h
            w = (xmax - xmin) / img_w
            h = (ymax - ymin) / img_h

            # Skriv YOLO-rad
            out.write(f"{cls_id} {x_center} {y_center} {w} {h}\n")


# %% [markdown]
# ## 5. Mappa klasser

# %% [markdown]
# ### 5. 2 Mappa YOLO‑klasser från dataset1 och dataset3 till master‑klasser

# %% [markdown]
# Dataset1 och dataset3 använder egna YOLO‑class_id som inte överensstämmer mellan dataset. För att kunna förena alla dataset i en gemensam master‑klasslista måste deras numeriska ID först översättas till faktiska klassnamn med hjälp av respektive YAML‑fil. Därefter mappas klassnamnen vidare till rätt master‑klass‑ID, vilket gör att dataset1 och dataset3 får samma klassstruktur som dataset2 inför sammanslagningen.

# %%
unknown = set()

for name, paths in datasets.items():
    with open(paths["yaml"], "r") as f:
        data = yaml.safe_load(f)
        id_to_name = {str(i): cls for i, cls in enumerate(data["names"])}

    for file in os.listdir(paths["labels"]):
        if not file.endswith(".txt"):
            continue

        input_path = os.path.join(paths["labels"], file)

        with open(input_path, "r") as f:
            for line in f:
                parts = line.split()
                old_id = parts[0]
                class_name = id_to_name.get(old_id, None)
                if class_name is None:
                    continue
                if class_name not in master_classes:
                    unknown.add(class_name)

print(unknown)


# %%
import os
import yaml

# Output folder for mapped labels
output_path = "../data/pre_split/labels"
os.makedirs(output_path, exist_ok=True)

# Define dataset paths (raw input)
datasets = {
    "dataset1": {
        "labels": "../data/raw/dataset1/labels",
        "yaml": "../data/raw/dataset1/ppe_data.yaml"
    },
    "dataset3": {
        "labels": "../data/raw/dataset3/labels",
        "yaml": "../data/raw/dataset3/data.yaml"
    }
}

# Master class list
master_classes = [
    "helmet", "vest", "gloves", "goggles", "mask",
    "ear_protection", "safety_shoes", "overall",
    "head", "face", "ear", "hands", "foot",
    "person", "machine", "vehicle", "safety_cone"
]

# Correct mapping including NO-classes
name_to_master = {
    # PPE
    "Hardhat": "helmet",
    "Helmet": "helmet",

    "Safety Vest": "vest",
    "Vest": "vest",

    "Mask": "mask",

    "Safety Cone": "safety_cone",

    # Person / machine
    "Person": "person",
    "machinery": "machine",

    # NO-classes → map to body parts
    "NO-Hardhat": "head",
    "NoHelmet": "head",

    "NO-Mask": "face",

    "NO-Safety Vest": "person",
    "NoVest": "person"
}

for name, paths in datasets.items():

    # Load YAML → build ID → class name mapping
    with open(paths["yaml"], "r") as f:
        data = yaml.safe_load(f)

        names = data["names"]

        # Support both list- and dict-based YOLO yamls
        if isinstance(names, dict):
            id_to_name = {str(k): v for k, v in names.items()}
        else:
            id_to_name = {str(i): v for i, v in enumerate(names)}

    # Convert YOLO ID → class name → master ID
    for file in os.listdir(paths["labels"]):
        if not file.endswith(".txt"):
            continue

        input_path = os.path.join(paths["labels"], file)
        output_file = os.path.join(output_path, file)

        lines_out = []

        with open(input_path, "r") as f:
            for line in f:
                parts = line.split()
                old_id = parts[0]

                # Convert dataset-specific ID → class name
                class_name = id_to_name.get(old_id)
                if class_name is None:
                    continue

                # Normalize via mapping
                class_key = name_to_master.get(class_name, class_name)

                # Skip if still unknown
                if class_key not in master_classes:
                    continue

                # Convert to master ID
                new_id = master_classes.index(class_key)

                # Replace ID
                parts[0] = str(new_id)
                lines_out.append(" ".join(parts))

        # Write updated labels (can be empty by design)
        with open(output_file, "w") as f:
            f.write("\n".join(lines_out))


# %% [markdown]
# ## 6. Klassräkning och visualisering

# %% [markdown]
# Syftet här är att få en tydlig överblick över hur många objekt som finns per klass i det färdiga datasetet. Resultatet används för att upptäcka obalanser och avgöra om vissa klasser behöver förstärkas eller filtreras bort. Diagrammet genereras i samma stil som bilden du visade.

# %%
import os
import matplotlib.pyplot as plt  

labels_path = "../data/pre_split/labels"

# 17 master classes
master_classes = [
    "helmet", "vest", "gloves", "goggles", "mask",
    "ear_protection", "safety_shoes", "overall",
    "head", "face", "ear", "hands", "foot",
    "person", "machine", "vehicle", "safety_cone"
]

# init counter
counts = {i: 0 for i in range(len(master_classes))}

# count class IDs
for file in os.listdir(labels_path):
    if not file.endswith(".txt"):
        continue

    with open(os.path.join(labels_path, file), "r") as f:
        for line in f:
            cls_id = int(line.split()[0])
            counts[cls_id] += 1

print("Counting done")


# %%
# convert to sorted lists
total = sum(counts.values())
sorted_items = sorted(counts.items(), key=lambda x: x[1], reverse=True)

sorted_classes = [master_classes[i] for i, _ in sorted_items]
sorted_counts = [c for _, c in sorted_items]
sorted_percent = [(c / total) * 100 for c in sorted_counts]

# matplotlib default color cycle (same style as din bild)
colors = plt.rcParams['axes.prop_cycle'].by_key()['color']

plt.figure(figsize=(18, 8))
bars = plt.bar(sorted_classes, sorted_counts, color=colors)

# add percentage text above each bar
for bar, pct in zip(bars, sorted_percent):
    height = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height + (total * 0.005),
        f"{pct:.1f}%",
        ha='center',
        va='bottom',
        fontsize=12
    )

plt.title("Distribution of Instances", fontsize=20)
plt.xlabel("Categories", fontsize=16)
plt.ylabel("Instances", fontsize=16)

plt.xticks(rotation=45, ha="right")
plt.tight_layout()
plt.show()

# print table of counts
print("\nKategori\tAntal")
print("-" * 30)
for cls_id, cls_name in enumerate(master_classes):
    print(f"{cls_name}\t{counts[cls_id]}")


# %% [markdown]
# ## 7. Skapa data.yaml

# %% [markdown]
# Det här steget definierar datasetets struktur så att YOLO kan hitta bilder och etiketter.
# Sökvägarna till train/val/test anges och alla 17 master‑klasser listas i rätt ordning.
# data.yaml fungerar som modellens karta över datasetet och är ett krav för att starta träningen.
# 
# Se /config/data.yaml

# %% [markdown]
# ## 8. Dela dataset i train/val/test

# %% [markdown]
# Alla bilder och labels ligger nu i pre_split/. Detta steg delar upp datasetet i 70% train, 15% val, 15% test och flyttar varje bild + matchande label till rätt YOLO‑struktur i processed/.

# %%
import os
import shutil
from sklearn.model_selection import train_test_split

# Paths
base = "../data"
pre_images = os.path.join(base, "pre_split/images")
pre_labels = os.path.join(base, "pre_split/labels")

out_images = os.path.join(base, "processed/images")
out_labels = os.path.join(base, "processed/labels")

# Create output folders
splits = ["train", "val", "test"]
for split in splits:
    os.makedirs(os.path.join(out_images, split), exist_ok=True)
    os.makedirs(os.path.join(out_labels, split), exist_ok=True)

# List all images
images = [f for f in os.listdir(pre_images) if f.lower().endswith((".jpg", ".png", ".jpeg"))]

# Train/val/test split (70/15/15)
train_imgs, temp_imgs = train_test_split(images, test_size=0.30, random_state=42)
val_imgs, test_imgs = train_test_split(temp_imgs, test_size=0.50, random_state=42)

splits_dict = {
    "train": train_imgs,
    "val": val_imgs,
    "test": test_imgs
}

# Move files
for split, files in splits_dict.items():
    for img in files:
        label = os.path.splitext(img)[0] + ".txt"

        src_img = os.path.join(pre_images, img)
        src_lbl = os.path.join(pre_labels, label)

        dst_img = os.path.join(out_images, split, img)
        dst_lbl = os.path.join(out_labels, split, label)

        shutil.copy2(src_img, dst_img)

        if os.path.exists(src_lbl):
            shutil.copy2(src_lbl, dst_lbl)

# Print the number of images assigned to each split
print("Train:", len(train_imgs))
print("Val:", len(val_imgs))
print("Test:", len(test_imgs))

# %% [markdown]
# ## 9. Träna modellen

# %% [markdown]
# 
# Det här steget startar den faktiska träningen av YOLO‑modellen med det färdiga datasetet och konfigurationsfilen data.yaml. Modellen laddas, tränas i 100 epochs och sparar automatiskt alla resultat, loggar och best.pt i projektets struktur.

# %%
from ultralytics import YOLO 

model = YOLO("yolov8n.pt")

model.train(
    data="../config/data.yaml",
    epochs=100,
    imgsz=416,
    batch=16,
    device=0,
    workers=2,
    amp=True,
    plots=True,
    show=False,
    visualize=False
    name = "model1"
)

# %% [markdown]
# ## 10. Visualisering av träningsresultat

# %% [markdown]
# ### 10. 1 Tränings- och valideringsgrafer

# %% [markdown]
# Visualiseringarna används för att utvärdera hur modellen utvecklats under träningen. Genom att plotta förlustkurvor, prestandamått och confusion matrix går det att se om modellen konvergerar stabilt, om vissa klasser är svårare än andra och om det finns tecken på överträning eller obalans i datan. Dessa grafer fungerar som beslutsunderlag inför nästa moment i pipelinen.

# %%
import pandas as pd
import matplotlib.pyplot as plt

# Läs CSV
df = pd.read_csv("./runs/detect/model1/results.csv")

# --- TRAIN LOSSES ---
plt.figure(figsize=(10,5))
plt.plot(df["epoch"], df["train/box_loss"], label="train/box_loss")
plt.plot(df["epoch"], df["train/cls_loss"], label="train/cls_loss")
plt.plot(df["epoch"], df["train/dfl_loss"], label="train/dfl_loss")
plt.title("Training Losses")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.grid(True)
plt.legend()
plt.show()

# --- VAL LOSSES ---
plt.figure(figsize=(10,5))
plt.plot(df["epoch"], df["val/box_loss"], label="val/box_loss")
plt.plot(df["epoch"], df["val/cls_loss"], label="val/cls_loss")
plt.plot(df["epoch"], df["val/dfl_loss"], label="val/dfl_loss")
plt.title("Validation Losses")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.grid(True)
plt.legend()
plt.show()

# --- METRICS ---
plt.figure(figsize=(10,5))
plt.plot(df["epoch"], df["metrics/precision(B)"], label="Precision")
plt.plot(df["epoch"], df["metrics/recall(B)"], label="Recall")
plt.plot(df["epoch"], df["metrics/mAP50(B)"], label="mAP50")
plt.plot(df["epoch"], df["metrics/mAP50-95(B)"], label="mAP50-95")
plt.title("Metrics Over Epochs")
plt.xlabel("Epoch")
plt.ylabel("Score")
plt.grid(True)
plt.legend()
plt.show()


# %% [markdown]
# TRAINING LOSSES
# 
# · box_loss (hur bra modellen ritar boxar):
# 
# Startar runt 1.44 och sjunker stabilt ner till 0.97 => Tydlig förbättring, modellen blir successivt bättre på att placera bounding boxes.
# 
# · cls_loss (klassificeringsfel):
# 
# Startar högt på 2.67 och faller hela vägen ner till 0.68 => Största förbättringen av alla losses, modellen lär sig klasserna snabbt och konsekvent.
# 
# · dfl_loss (kant‑precision):
# 
# Går från 1.34 till 1.05 => Långsam men stabil minskning, modellen blir mer exakt i box‑kanterna.
# 
# VALIDATION LOSSES
# 
# · val/box_loss (box‑fel på val‑data):
# 1.40 till 1.09 => Stabil minskning, ingen överträning, modellen generaliserar bra.
# 
# · val/cls_loss (klassificeringsfel på val‑data):
# 
# 1.62 till 0.75 => Stor förbättring, modellen lär sig klasserna även utanför träningsdatan.
# 
# · val/dfl_loss (kant‑precision på val‑data):
# 
# 1.28 till 1.06 => Låg och stabil, modellen håller precisionen även på val‑data.
# 
# METRICS
# 
# · Precision (hur ofta modellen har rätt när den hittar något):
# 
# 0.60 till 0.70 => Stabil ökning, modellen gör färre falska positiva.
# 
# · Recall (hur många riktiga objekt modellen hittar):
# 
# 0.22 till 0.47 => Tydlig förbättring, men fortfarande lägre än precision => modellen missar fortfarande objekt men blir bättre.
# 
# · mAP50 (träffsäkerhet vid IoU 0.50):
# 0.23 till 0.52 => Bra ökning, modellen blir betydligt mer träffsäker.
# 
# · mAP50‑95 (träffsäkerhet över flera IoU‑nivåer):
# 0.13 till 0.32 = > Stabil förbättring, men som vanligt lägre än mAP50 => modellen är okej på grova träffar men svagare på exakta.

# %% [markdown]
# - SAMMANFATTNING
# 
# . Alla training losses går ner => modellen lär sig stabilt.
# 
# . Alla validation losses går ner => ingen överträning.
# 
# . Precision ökar => modellen gissar mer korrekt.
# 
# . Recall ökar => modellen hittar fler objekt.
# 
# . mAP50 och mAP50‑95 ökar => modellen blir mer träffsäker över tid.

# %% [markdown]
# ### 10. 2 Confusion Matrix – modellens träffsäkerhet

# %%
from ultralytics import YOLO
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

# Load the trained YOLO model
model = YOLO("runs/detect/model1/weights/best.pt")

# Run validation to get metrics, including the confusion matrix
metrics = model.val()

# Extract the confusion matrix (numpy array) and convert to integers
cm = metrics.confusion_matrix.matrix.astype(int)

# Remove the first row and column (background class)
cm = cm [:len(model.names), :len(model.names)]

# Get class names from the model
class_names = list(model.names.values())

# Save the confusion matrix as CSV in the same folder as results.csv
pd.DataFrame(cm, columns=class_names, index=class_names).to_csv("runs/detect/model1/confusion_matrix.csv", index=True)

# Read the saved CSV file as integers (for plotting)
cm = pd.read_csv("runs/detect/model1/confusion_matrix.csv", index_col=0).astype(int)

# Plot the confusion matrix using seaborn
plt.figure(figsize=(14,12))
sns.heatmap(cm, cmap="plasma", annot=True, fmt="d",
            xticklabels=class_names, yticklabels=class_names)
plt.title("Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("True")
plt.show()


# %% [markdown]
# ### Sammanfattning av confusion matrix
# 
# . Klasser med hög träffsäkerhet
# (head, face, ear, hands, person, machine, safety_cone)
# 
# Dessa klasser uppvisar en stark diagonal i confusion matrix och mycket få felklassificeringar. Modellen identifierar dem konsekvent och robust även i varierande miljöer.
# 
# . Klasser med måttlig träffsäkerhet
# (helmet, vest, gloves, goggles, mask, safety_shoes)
# 
# Prestandan är god men inte optimal. Modellen gör främst misstag mot background eller visuellt liknande klasser. Detta indikerar att ytterligare variation i träningsdata kan förbättra generaliseringsförmågan.
# 
# . Klasser med låg träffsäkerhet (ear_protection, overall, foot)
# 
# Dessa klasser är tydligt underrepresenterade i datasetet och uppvisar låg diagonal samt hög andel felklassificeringar. Modellen saknar tillräckligt många exempel för att lära sig deras visuella egenskaper.
# 
# . Vanliga felklassificeringsmönster
# 
# Små objekt klassificeras ofta som background.
# 
# Visuellt liknande klasser blandas, exempelvis gloves ↔ hands och helmet ↔ head.
# 
# Objekt med låg kontrast eller delvis täckning missas oftare.
# 
# . Datasetrelaterade begränsningar
# Flera PPE‑klasser är kraftigt underrepresenterade, vilket påverkar modellens förmåga att lära sig dessa kategorier. Detta syns tydligt i confusion matrix där svaga klasser har låg diagonal och hög spridning.

# %% [markdown]
# ## 11. Testa bilder

# %% [markdown]
# Här testar vi den tränade modellen på riktiga testbilder för att se hur den beter sig i praktiken. Målet är att kontrollera att objekten hittas korrekt, att bounding boxes ritas som de ska och att confidence‑värdena ser rimliga ut. Detta är ett viktigt moment innan modellen exporteras och används i deployment.

# %%
import os
import random
import gc
import matplotlib.pyplot as plt
from ultralytics import YOLO
from PIL import Image

# Load the trained model
model = YOLO("runs/detect/model1/weights/best.pt")

# Path to the test images
test_folder = "../data/processed/images/test"

# Get all JPG images in the folder
image_files = [f for f in os.listdir(test_folder) if f.lower().endswith(".jpg")]

# Select 3 random images for visual inspection
random_images = random.sample(image_files, 3)

print("Showing 3 random test images...")

for img_name in random_images:
    img_path = os.path.join(test_folder, img_name)

    results = model(img_path)[0]
    pred_img = results.plot()

    plt.figure(figsize=(8, 8))
    plt.imshow(pred_img)
    plt.axis("off")
    plt.title(img_name)
    plt.show()

    gc.collect()

# Create output folder for saving ALL inference results
output_folder = "test_results_model1"
os.makedirs(output_folder, exist_ok=True)

# Save inference results for ALL test images
print("Saving all inference results to:", output_folder)

for img_name in image_files:
    img_path = os.path.join(test_folder, img_name)

    results = model(img_path)[0]
    pred_img = results.plot()

    save_path = os.path.join(output_folder, img_name)
    Image.fromarray(pred_img).save(save_path)

    gc.collect()


# %% [markdown]
# ## 12. Exportera modellen

# %% [markdown]
# ### 12. 1 Exportera till ONNX

# %% [markdown]
# ONNX är ett standardiserat format som gör modellen kompatibel med många olika plattformar och språk. Det är det vanligaste valet för industriell deployment eftersom ONNX Runtime är snabbt, stabilt och fungerar i både Python, C++, .NET och edge‑enheter

# %%
from ultralytics import YOLO

model = YOLO("runs/detect/model1/weights/best.pt")
model.export(format="onnx")

# %% [markdown]
# ### 12. 2 Exportera till TensorRT

# %% [markdown]
# TensorRT används när modellen ska köras på NVIDIA‑hårdvara med maximal hastighet. Det är optimerat för realtid, robotik och industriella system där låg latens är kritiskt.

# %%
from ultralytics import YOLO

model = YOLO("runs/detect/model1/weights/best.pt")
model.export(format="engine")

# %% [markdown]
# ### 12. 3 Exportera till TorchScript

# %% [markdown]
# TorchScript används när modellen ska integreras i C++‑miljöer eller PyTorch‑baserade produktionssystem där Python inte är tillgängligt. Det är ett stabilt format för embedded‑deployment.

# %%
from ultralytics import YOLO

model = YOLO("runs/detect/model1/weights/best.pt")
model.export(format="torchscript")

# %% [markdown]
# ### 12. 4 Förbered för deployment

# %% [markdown]
# Alla exporterade modeller samlas i en strukturerad mapp för att underlätta distribution, testning och integration i olika system. Detta steg säkerställer att modellen är redo att användas i verkliga applikationer.

# %% [markdown]
# ## 13. Testa video

# %% [markdown]
# ### 13. 1 Kör inference på video

# %% [markdown]
# Här testas modellen på en videofil för att se hur den presterar bild‑för‑bild. Målet är att kontrollera att detektionen fungerar i rörelse, att bounding boxes följer objekten och att modellen klarar variationer i ljus och perspektiv.

# %%
import cv2
from ultralytics import YOLO

# Load model
model = YOLO("runs/detect/model1/weights/best.pt")

# Open video
video_path = "../data/videos/video_01.mp4"
cap = cv2.VideoCapture(video_path)

# Loop through frames
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Run inference
    results = model(frame)[0]
    annotated = results.plot()

    # Show annotated frame
    cv2.imshow("YOLO Video Inference", annotated)

    key = cv2.waitKey(1)

    # Pause video on any key except ESC
    if key != -1 and key != 27:
        cv2.waitKey(0)

    # ESC to exit
    if key == 27:
        break

cap.release()
cv2.destroyAllWindows()

# %% [markdown]
# ### 13. 2 FPS‑test

# %% [markdown]
# FPS (Frames Per Second) visar hur snabbt modellen kan bearbeta video. Detta är avgörande för realtidsanvändning i industriella miljöer. Ett värde runt 20–30 FPS räknas som realtid.

# %%
import time
import cv2
from ultralytics import YOLO

# Load model
model = YOLO("runs/detect/model1/weights/best.pt")

# Open video
video_path = "../data/videos/video_01.mp4"
cap = cv2.VideoCapture(video_path)

# Start counters
frame_count = 0
start_time = time.time()

# Process video frame-by-frame
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Run inference without showing or saving anything
    model(frame)
    frame_count += 1

# End time
end_time = time.time()
cap.release()

# Calculate FPS
fps = frame_count / (end_time - start_time)
print(f"FPS: {fps:.2f}")


# %% [markdown]
# - Slutsats
# 
# Modellen uppnår cirka 40 FPS, vilket innebär att den kan behandla videoström i realtid med god marginal. Resultatet visar att modellen är tillräckligt snabb för praktisk användning i ett övervaknings‑ eller säkerhetssystem där snabb respons är viktig. Prestandan är stabil och indikerar att modellen är effektiv även utan GPU‑optimering.

# %% [markdown]
# ### 13. 3 Stabilitetstest

# %% [markdown]
# Stabilitetstestet analyserar hur modellen beter sig över tid. Vi tittar på om bounding boxes hoppar, om objekt tappas bort, om confidence‑värden fladdrar och om modellen klarar rörelse och perspektivskiften.
# 
# Kod (spara video med bounding boxes):

# %%
import cv2
from ultralytics import YOLO

# Load trained YOLO model
model = YOLO("runs/detect/model1/weights/best.pt")

# Input and output video paths
input_video = "../data/videos/video_01.mp4"
output_video = "../results/video_results_model1.mp4"

# Open input video for reading
cap = cv2.VideoCapture(input_video)

# Define video writer settings (codec, fps, resolution)
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Create video writer for saving annotated video
out = cv2.VideoWriter(output_video, fourcc, fps, (w, h))

# Process video frame by frame
while True:
    # Read next frame from video
    ret, frame = cap.read()
    if not ret:
        break  # End of video

    # Run YOLO model on the current frame
    results = model(frame)[0]

    # Draw bounding boxes and labels on the frame
    annotated = results.plot()

    # Write annotated frame to output video
    out.write(annotated)

    # OPTIONAL: Show the video live on screen
    cv2.imshow("Stability Test", annotated)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release video reader and writer
cap.release()
out.release()
cv2.destroyAllWindows()

print("Saved:", output_video)


# %% [markdown]
# ## 14. Tracking (ByteTrack)

# %% [markdown]
# Nästa steg handlar om att hämta ut själva tracking‑informationen från YOLO + ByteTrack.
# Det innebär att varje frame i videon kan ge strukturerad data som:
# 
# . objekt‑ID
# 
# . klass
# 
# . bounding box
# 
# . confidence
# 
# . frame‑nummer
# 
# Denna data används sedan för vidare analys, till exempel tid i zon, rörelsemönster eller PPE‑status över tid.

# %%
from ultralytics import YOLO

# Load trained YOLO model
model = YOLO("runs/detect/model1/weights/best.pt")

# Stream-safe tracking to prevent RAM accumulation
results = model.track(
    source="../data/videos/video_01.mp4",   # Path to the input video file
    tracker="bytetrack.yaml",               # ByteTrack configuration
    stream=True,                            # Process one frame at a time (prevents RAM overflow)
    show=True,                              # Display processed frames
    save=True                               # Save output video
)

# Iterate through streamed results (no RAM buildup)
for r in results:
    pass


# %% [markdown]
# ### 14. 2 Extraktion av tracking‑data från YOLO + ByteTrack

# %% [markdown]
# Detta steg handlar om att hämta ut strukturerad tracking‑data från YOLO + ByteTrack under videobearbetning.
# Varje frame kan ge information om objekt‑ID, klass, bounding box och confidence.
# Denna data används för vidare analys, exempelvis tid i zon, rörelsemönster eller PPE‑status över tid.

# %%
import csv
from ultralytics import YOLO

# Load trained YOLO model
model = YOLO("runs/detect/model1/weights/best.pt")

# Open CSV file for writing tracking data
csv_file = open("tracking_log.csv", "w", newline="")
csv_writer = csv.writer(csv_file)

# Write CSV header
csv_writer.writerow(["frame", "id", "class", "confidence", "x1", "y1", "x2", "y2"])

# Stream-safe tracking to avoid RAM accumulation
results = model.track(
    source="../data/videos/video_01.mp4",   # Path to the input video file
    tracker="bytetrack.yaml",               # ByteTrack configuration file
    stream=True,                            # Process one frame at a time
    show=True,                              # Display processed frames
    save=True                               # Save output video with annotations
)

frame_index = 0  # Frame counter

# Iterate through streamed tracking results
for r in results:
    boxes = r.boxes  # Extract bounding boxes for the current frame

    # Loop through all detected objects in the frame
    for box in boxes:
        obj_id = int(box.id) if box.id is not None else -1     # Unique ByteTrack ID
        cls = int(box.cls)                                     # Predicted class index
        conf = float(box.conf)                                 # Confidence score
        x1, y1, x2, y2 = box.xyxy[0].tolist()                  # Bounding box coordinates

        # Write tracking data to CSV file
        csv_writer.writerow([frame_index, obj_id, cls, conf, x1, y1, x2, y2])

    frame_index += 1  # Increase frame counter

# Close CSV file after processing
csv_file.close()


# %% [markdown]
# ## 15. Real‑time inference pipeline

# %% [markdown]
# Detta steg beskriver hur YOLO‑modellen körs i realtid med en kamera‑stream.
# Pipeline består av fyra delar:
# 
# . Kamera‑input
# 
# . Pre‑processing
# 
# . Inference + tracking
# 
# . Post‑processing och FPS‑optimering

# %%
import cv2
from ultralytics import YOLO
import time

# Load trained YOLO model
model = YOLO("runs/detect/model1/weights/best.pt")

# Open webcam (0 = default camera)
cap = cv2.VideoCapture(0)

# Check if camera opened successfully
if not cap.isOpened():
    print("Error: Could not open camera.")
    exit()

# Real-time loop
while True:
    start_time = time.time()  # Start timer for FPS calculation

    ret, frame = cap.read()
    if not ret:
        break  # Stop if frame cannot be read

    # Run YOLO tracking on the current frame
    results = model.track(
        source=frame,               # Directly pass the frame
        tracker="bytetrack.yaml",        # Use built-in ByteTrack
        stream=False,               # Single-frame inference
        verbose=False               # Disable console spam
    )

    # YOLO draws everything itself (boxes, IDs, class names, confidence)
    annotated_frame = results[0].plot()

    # Calculate FPS
    fps = 1 / (time.time() - start_time)

    # Display FPS on screen
    cv2.putText(
        annotated_frame,
        f"FPS: {fps:.1f}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    # Show the annotated frame
    cv2.imshow("Real-Time YOLO Tracking", annotated_frame)

    # Exit on ESC key
    if cv2.waitKey(1) & 0xFF == 27:
        break

# Release camera and close windows
cap.release()
cv2.destroyAllWindows()


# %% [markdown]
# # Del II - Safety Logic Engine

# %% [markdown]
# ## 1. Objekt‑kombinationer

# %% [markdown]
# här bygger vi grunden till Safety Logic Engine: att kombinera objekt i samma frame och skapa relationer mellan dem.
# Vår modell ger oss: ID, klass, bounding box och confidence mnr Yolo förstår inte relationer därför skapar vi en datastruktur som kan:
# . Samala alla objekt i en framme.
# 
# . Gruppera dem oer ID
# 
# . Skapa relationer mellan objekt
# 
# . Matcha PPE-objekt till personer
# 
# . Matcha personer till maskiner
# 
# . returnera en strukturerad frame-state
# 

# %% [markdown]
# 

# %%
import numpy as np

# 1. Object combinations

def extract_objects_from_yolo(results, model):
    """
    Extracts all detected objects from a YOLO result and converts them
    into a structured list containing ID, class, bounding box, center point,
    and confidence score.
    """
    objects = []

    # YOLO returns a list of results; only the first frame is used here
    r = results[0]

    # If no detections exist, return an empty list
    if r.boxes is None:
        return objects

    # Loop through every detected bounding box
    for box in r.boxes:

        # Tracking ID (if no ID exists, assign -1)
        obj_id = int(box.id) if box.id is not None else -1

        # Class index and class name
        cls_id = int(box.cls[0])
        class_name = model.names[cls_id]

        # Confidence score
        conf = float(box.conf[0])

        # Bounding box coordinates in xyxy format: (x1, y1, x2, y2)
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        bbox = np.array([x1, y1, x2, y2])

        # Center point of the bounding box
        center = np.array([(x1 + x2) / 2, (y1 + y2) / 2])

        # Store the object in a structured dictionary
        objects.append({
            "id": obj_id,
            "class": class_name,
            "bbox": bbox,
            "center": center,
            "conf": conf
        })

    return objects


def compute_distance(obj1, obj2):
    """
    Computes the Euclidean distance between two objects based on
    their center points.
    """
    return np.linalg.norm(obj1["center"] - obj2["center"])


def match_objects(objects, max_distance=120):
    """
    Compares all objects with each other and creates a list of relations
    for objects that are within a specified distance threshold.

    Each relation contains:
    - object 1 ID
    - object 2 ID
    - distance between them
    - class names for both objects
    """
    relations = []

    # Compare each object with every other object (pairwise comparison)
    for i in range(len(objects)):
        for j in range(i + 1, len(objects)):

            # Compute distance between the two objects
            d = compute_distance(objects[i], objects[j])

            # If the distance is below the threshold, store the relation
            if d <= max_distance:
                relations.append({
                    "obj1": objects[i]["id"],
                    "obj2": objects[j]["id"],
                    "distance": d,
                    "class1": objects[i]["class"],
                    "class2": objects[j]["class"]
                })

    return relations


def build_frame_state(objects, relations):
    """
    Creates a structured frame-state containing all objects and all
    relations for the current frame. This structure is used by the
    Safety Logic Engine in later stages.
    """
    return {
        "objects": objects,
        "relations": relations
    }

# %% [markdown]
# ## 2. Regler & Alerts

# %% [markdown]
# I detta kapitel skapas de första säkerhetsreglerna.
# Reglerna använder frame‑state från steg 1 för att avgöra om något är säkert eller inte.
# Varje regel returnerar en alert med typ, beskrivning och vilka objekt som är inblandade.
# 
# Detta är grunden för hela Safety Logic Engine.

# %%
# 2. Regler & Alerts

def check_missing_ppe(frame_state):
    """
    Rule: Detecte personne who do not have a required PPE items nearby.
    This is a simple placeholder rule that checks if a person has any
    PPE items (helmet, vest, gloves, etc.) within a certain distance.
    """
    alerts = []
    objects = frame_state["objects"]
    relations = frame_state["relations"]

    # Loop through all persons
    for obj in objects:
        if obj["class"] != "person":
            continue

        person_id = obj["id"]

        # Check if this person has any PPE objects matched
        has_ppe = False
        for rel in relations:

            #Check if the other object is PPE
            if rel["obj1"] == person_id or rel["obj2"] == person_id:
                # Check if the other object is a PPE
                if rel["class1"] in ["helmet", "vest"] or rel["class2"] in ["helmet", "vest"]:
                    has_ppe = True
                    break

        # If no PPE found, create an alert
        if not has_ppe:
            alerts.append({
                "type": "Missing PPE",
                "severity": "warning",
                "description": f"Person {person_id} is not wearing required PPE."
                "person_id": person_id
            })
    
    return alerts

def check_person_near_machine(frame_state, distance_threshold=150):
    """
    Rule: Detects persons who are too close to a machine.
    Uses relation distance to determine proximity.
    """
    alerts = []
    relations = frame_state["relations"]

    # Loop through all relation between objetcts
    for rel in relations:
        class1 = rel["class1"]
        class2 = rel["class2"]

        # Check if relation is between person and machine
        if (class1 == "person" and class2 == "machine") or \
              (class1 == "machine" and class2 == "person"):
    
                # If distance is below threshold, create an alert
                if rel["distance"] <= distance_threshold:
                    alerts.append({
                        "type": "person_near_machine",
                        "severity": "danger",
                        "description": f"Person {rel['obj1']} detected too close to a machine.",
                        "obj1": rel["obj1"] ,
                        "obj2" : rel["obj2"],
                        "distance": rel["distance"]
                    })

    return alerts

def evaluate_frame_rules(frame_state):
    """ Evaluates all safety rules for the current frame and returns 
    a combined list of alerts. 
    """ 
    alerts = [] 
     
    # Apply each rule 
    alerts.extend(check_missing_ppe(frame_state)) 
    alerts.extend(check_person_near_machine(frame_state)) 
     
    return alerts


# %% [markdown]
# ## 3. PPE‑kontroll

# %% [markdown]
# PPE‑kontrollen analyserar relationerna mellan personer och PPE‑objekt för att avgöra om varje person har korrekt skyddsutrustning. Logiken bygger på frame‑state från tidigare steg och kontrollerar om hjälm, väst eller andra PPE‑objekt finns inom ett rimligt avstånd från personen. Resultatet är en lista av PPE‑statusar som senare används av Safety Logic Engine.

# %%

# PPE Check module

def check_ppe_for_person(person_id, relations, required_ppe):
    """
    Checks if a specific person has all required PPE items nearby.
    Uses relation data to determine if PPE objects are close enough.
    """
    found_items = set()

    # Loop through all relations to find PPE linked to this person
    for rel in relations:
        # Relation must involve this person
        if rel["obj1"] == person_id or rel["obj2"] == person_id:

            # Identify the other object's class
            other_class = rel["class1"] if rel["obj2"] == person_id else rel["class2"]

            # If the other object is PPE, mark it as found
            if other_class in required_ppe:
                found_items.add(other_class)

    # Determine which PPE items are missing
    missing_items = [item for item in required_ppe if item not in found_items]

    return missing_items


def evaluate_ppe(frame_state, required_ppe=["helmet", "vest"]):
    """
    Evaluates PPE compliance for all persons in the frame.
    Returns a list of PPE alerts for persons missing required items.
    """
    alerts = []
    objects = frame_state["objects"]
    relations = frame_state["relations"]

    # Loop through all detected objects and filter persons
    for obj in objects:
        if obj["class"] != "person":
            continue

        person_id = obj["id"]

        # Check which PPE items this person is missing
        missing = check_ppe_for_person(person_id, relations, required_ppe)

        # If any PPE is missing, create an alert
        if len(missing) > 0:
            alerts.append({
                "type": "ppe_missing",
                "severity": "warning",
                "description": "Person missing required PPE items.",
                "person_id": person_id,
                "missing_items": missing
            })

    return alerts


# %% [markdown]
# ##  4. Riskzoner

# %% [markdown]
# Riskzoner används för att identifiera farliga områden i bilden där personer inte får befinna sig. Zonerna kan vara statiska (fördefinierade områden i bilden) eller dynamiska (områden runt maskiner). Logiken kontrollerar om en persons position hamnar inom någon riskzon och genererar alerts när det sker.

# %%

# Risk zone module

def point_in_polygon(point, polygon):
    """
    Determines whether a 2D point lies inside a polygon.
    Uses the ray-casting algorithm.
    """
    x, y = point
    inside = False
    n = len(polygon)

    # Loop through polygon edges
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]

        # Check if the point is between the y-range of the edge
        if ((y1 > y) != (y2 > y)):
            # Compute x-coordinate of intersection with the horizontal ray
            x_intersect = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-6) + x1

            # Toggle inside state if the ray crosses the edge
            if x < x_intersect:
                inside = not inside

    return inside


def check_static_risk_zones(frame_state, risk_zones):
    """
    Checks if any person is inside predefined static risk zones.
    Each risk zone is defined as a polygon of (x, y) points.
    """
    alerts = []
    objects = frame_state["objects"]

    # Loop through all detected persons
    for obj in objects:
        if obj["class"] != "person":
            continue

        person_id = obj["id"]
        center = obj["center"]

        # Check each risk zone polygon
        for zone_id, polygon in enumerate(risk_zones):
            if point_in_polygon(center, polygon):
                alerts.append({
                    "type": "static_risk_zone",
                    "severity": "danger",
                    "description": "Person inside a static risk zone.",
                    "person_id": person_id,
                    "zone_id": zone_id
                })

    return alerts


def check_dynamic_machine_zones(frame_state, machine_buffer=180):
    """
    Creates dynamic risk zones around machines by expanding their bounding boxes.
    Detects persons who enter these machine danger areas.
    """
    alerts = []
    objects = frame_state["objects"]

    # Separate persons and machines
    persons = [o for o in objects if o["class"] == "person"]
    machines = [o for o in objects if o["class"] == "machine"]

    # Loop through all machines
    for machine in machines:
        x1, y1, x2, y2 = machine["bbox"]

        # Expand bounding box by buffer to create a danger zone
        danger_zone = [
            (x1 - machine_buffer, y1 - machine_buffer),
            (x2 + machine_buffer, y1 - machine_buffer),
            (x2 + machine_buffer, y2 + machine_buffer),
            (x1 - machine_buffer, y2 + machine_buffer)
        ]

        # Check if any person enters this zone
        for person in persons:
            if point_in_polygon(person["center"], danger_zone):
                alerts.append({
                    "type": "machine_risk_zone",
                    "severity": "critical",
                    "description": "Person inside a machine danger zone.",
                    "person_id": person["id"],
                    "machine_id": machine["id"]
                })

    return alerts


def evaluate_risk_zones(frame_state, static_zones=None):
    """
    Evaluates all risk zone rules (static and dynamic) and returns alerts.
    """
    alerts = []

    # Static zones (if provided)
    if static_zones is not None:
        alerts.extend(check_static_risk_zones(frame_state, static_zones))

    # Dynamic machine zones
    alerts.extend(check_dynamic_machine_zones(frame_state))

    return alerts

# %% [markdown]
# ## 5. Alert‑hantering

# %% [markdown]
# Alert‑hanteringen samlar alla alerts från tidigare moduler och strukturerar dem i ett gemensamt format.
# Systemet grupperar, sorterar och standardiserar alerts så att dashboard, loggning och real‑time pipeline kan använda dem utan extra logik.
# Detta är den centrala noden där alla säkerhetsmoduler möts.

# %%
# Alert management module

def normalize_alert(alert):
    """
    Ensures that every alert follows a consistent structure.
    Adds missing fields if necessary.
    """
    return {
        "type": alert.get("type", "unknown"),
        "severity": alert.get("severity", "info"),
        "description": alert.get("description", ""),
        "person_id": alert.get("person_id", None),
        "obj1": alert.get("obj1", None),
        "obj2": alert.get("obj2", None),
        "missing_items": alert.get("missing_items", None),
        "zone_id": alert.get("zone_id", None),
        "machine_id": alert.get("machine_id", None),
        "distance": alert.get("distance", None)
    }


def merge_alerts(*alert_lists):
    """
    Merges multiple alert lists into one unified list.
    Normalizes all alerts to ensure consistent formatting.
    """
    merged = []

    # Loop through all alert lists
    for alert_list in alert_lists:
        for alert in alert_list:
            merged.append(normalize_alert(alert))

    return merged


def sort_alerts(alerts):
    """
    Sorts alerts by severity level.
    Order: critical > danger > warning > info.
    """
    severity_order = {
        "critical": 4,
        "danger": 3,
        "warning": 2,
        "info": 1
    }

    # Sort alerts based on severity ranking
    return sorted(alerts, key=lambda a: severity_order.get(a["severity"], 0), reverse=True)


def evaluate_all_alerts(frame_state, static_zones=None):
    """
    Runs all safety modules and returns a fully processed alert list.
    Includes:
    - PPE checks
    - Person-machine proximity
    - Static risk zones
    - Dynamic machine zones
    """
    # Collect alerts from all modules
    alerts_ppe = evaluate_ppe(frame_state)
    alerts_rules = evaluate_frame_rules(frame_state)
    alerts_zones = evaluate_risk_zones(frame_state, static_zones)

    # Merge all alerts into one list
    merged = merge_alerts(alerts_ppe, alerts_rules, alerts_zones)

    # Sort alerts by severity
    sorted_alerts = sort_alerts(merged)

    return sorted_alerts


# %% [markdown]
# ## 6. Safety Engine – Samlad Pipeline

# %% [markdown]
# Det här steget binder ihop alla tidigare moduler:
# 
# . objekt‑extraktion
# 
# . objekt‑relationer
# 
# . regler
# 
# . PPE‑kontroll
# 
# . riskzoner
# 
# . alert‑hantering
# 
# Resultatet är en enda funktion som tar YOLO‑resultat => kör hela Safety Engine => returnerar en komplett lista av alerts för varje frame.
# 
# Detta är hjärtat av hela systemet.

# %%

# 6. Full pipeline

def run_safety_engine(results, model, static_zones=None):
    """
    Full safety engine pipeline.
    Takes YOLO results and returns all processed alerts for the frame.
    """

    # 1. Extract objects from YOLO output
    objects = extract_objects_from_yolo(results, model)

    # 2. Compute relations between objects
    relations = match_objects(objects)

    # 3. Build frame-state structure
    frame_state = build_frame_state(objects, relations)

    # 4. Evaluate all safety modules (PPE, rules, zones)
    alerts = evaluate_all_alerts(frame_state, static_zones)

    # 5. Return final sorted alert list
    return alerts


