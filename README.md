# LebRoad AI

LebRoad AI is a citizen-powered AI road monitoring platform designed for Lebanon.

The platform allows citizens to submit photographs of damaged roads and provide location information. A custom-trained YOLO object-detection model analyzes the image, detects visible road damage, and generates a maintenance-priority assessment.

Government users can review citizen reports through a dedicated dashboard, prioritize road inspections, update maintenance status, and provide progress updates that citizens can later track.

---

## Problem

Road damage is a significant infrastructure challenge, while road-condition reporting can be fragmented and difficult to prioritize.

Citizen complaints alone do not provide a standardized technical assessment of the reported damage.

LebRoad AI addresses this by using computer vision to automatically analyze submitted road photographs and organize reports according to detected damage severity.

---

## AI Model

LebRoad AI uses a fine-tuned YOLO object-detection model.

The model recognizes five road-damage categories:

1. Longitudinal Crack
2. Transverse Crack
3. Alligator Crack
4. Other Road Corruption
5. Pothole

The model was trained using road-damage images derived from the RDD2022 dataset.

For each detected object, the system produces:

- Damage class
- Bounding box
- AI confidence
- Approximate detected image area

A separate decision-support function combines damage type, detected area, confidence, and number of detected defects to estimate maintenance priority.

---

## Citizen Features

Citizens can:

- Upload a road-damage photograph
- Provide the area and road name
- Add a nearby landmark
- Submit a Google Maps location
- Add additional information
- Receive an AI road-damage assessment
- Receive a unique Report ID
- Track the status of their report

---

## Government Portal

Authorized road authorities can:

- Access a dedicated government dashboard
- View all citizen submissions
- View AI-analyzed road photographs
- Filter reports by maintenance priority
- Filter reports by status
- Review AI confidence and damage area
- View dashboard analytics
- Identify highly reported areas
- Open submitted locations in Google Maps
- Change maintenance status
- Add government notes

Reports follow the workflow:

New → Under Review → Scheduled → Resolved

---

## Citizen Tracking

Citizens can enter their Report ID to see:

- Current maintenance status
- Maintenance priority
- Road condition score
- Submitted road information
- AI analysis
- Government updates

---

## System Architecture

Citizen Submission

↓

YOLO Road-Damage Detection

↓

Maintenance-Priority Assessment

↓

SQLite Database

↓

Government Maintenance Dashboard

↓

Citizen Report Tracking

---

## Technology Stack

- Python
- Ultralytics YOLO
- PyTorch
- Streamlit
- SQLite
- OpenCV
- Pandas

---

## Dataset

The model was trained using the RDD2022 road-damage dataset.

The project uses five damage classes:

- Longitudinal Crack
- Transverse Crack
- Alligator Crack
- Other Corruption
- Pothole

A labeled training subset was divided into training and validation sets, while the original test data was preserved separately for evaluation.

---

## Running the Project

Create a virtual environment:

```bash
python -m venv .venv