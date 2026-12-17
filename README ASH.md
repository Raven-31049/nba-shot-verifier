# NBA Shot Verifier

**LA0666 Computer Vision | RTU Liepāja Academy | Fall 2026**

## Overview

NBA Shot Verifier is a computer vision prototype aimed at automated basketball shot verification from NBA broadcast footage. Potential applications include sports analytics and live betting event verification. The current implementation classifies cropped basketball objects and scoring-event images; it does not yet verify complete made or missed shots from video.

## Dataset

The Basket Recognition dataset from Roboflow Universe contains 656 annotated frames in COCO format. Bounding boxes were cropped using `tools/crop_from_coco.py`, and classes were capped at 300 images using `tools/balance_classes.py`.

| Class | Images |
|---|---:|
| Ball | 300 |
| Hoop | 296 |
| Made basket | 300 |
| Player | 300 |
| Referee | 300 |
| Shooting | 241 |
| **Total** | **1737** |

The grouped train/test split contains 1304 training and 433 test images. Filename prefixes keep images from the same clip together. Training augmentation increases the Random Forest training set to 2608 samples; test images are not augmented.

## Pipeline and experiments

| Stage | Final configuration | Finding |
|---|---|---|
| [1. Digital Data](1_digital-data/) | Folder source, 128 × 128 grayscale, grouped split | Consistent image dimensions and reduced leakage risk |
| [2. Cleaning](2_cleaning/) | Bilateral filter, diameter 5, sigma colour 20, sigma space 50 | Stronger filtering blurred useful details |
| [3. Improving](3_improving/) | CLAHE, clip limit 1 | Higher clip limits introduced unwanted edges |
| [4. Segmenting](4_segmenting/) | Otsu, inversion false, pass on original | Unmasked enhanced images improved overall classification |
| [5. Extracting](5_extracting/) | HOG and LBP, standard scaling | Smaller HOG cells capture finer details; larger LBP grid did not improve accuracy |
| [6A. Random Forest](6_random-forest/) | 500 trees, sqrt features, balanced class weights | Good inference speed and player recognition |
| [6B. Neural Network](6_neural-network/) | 64 × 64 input, 3 convolutional layers, 16 epochs | Better overall and made-basket recognition |
| [7. Demo Day](7_demo-day/) | HTML report | Combines experiments, predictions and quality gates |

### Preprocessing results

- Cleaning: demonstration image noise proxy decreased from 5.133 to 4.833; training noise proxy increased slightly from 0.8513 to 0.8862 but remained below its gate.
- Improving: mean contrast increased from 50.01 to 63.92; contrast of the dimmest 5% increased from 25.57 to 34.59.
- Segmenting: average contours decreased from 17.23 with adaptive thresholding to 5.60 with non-inverted Otsu. Empty masks: 0%; full masks: 1.669%.
- Extracting: HOG cell size was reduced from 16 to 8. The final feature vector contains 8260 values (8100 HOG and 160 LBP), with no NaN values.

### Model experiments

| Random Forest experiment | Test accuracy |
|---|---:|
| Masked baseline | 71.59% |
| Unmasked input | 72.52% |
| Balanced weights | 72.06% |
| 500 trees | 75.06% |
| Max features 0.1 | 75.75% |
| LBP grid 8, sqrt features | 73.21% |

The final 500-tree configuration uses square-root feature selection because the 0.1 alternative was substantially slower to train and had lower made-basket precision.

| CNN experiment | Test accuracy | Worst-class recall |
|---|---:|---:|
| 64 × 64, 40 epochs | 78.98% | 42.86% |
| 64 × 64, 16 epochs (selected) | 77.37% | 53.06% |
| 128 × 128, 16 epochs | 77.83% | 51.02% |

The selected CNN uses 16 initial filters, 64 dense units, dropout 0.3, learning rate 0.001 and batch size 32. Its 285894 parameters offer a smaller model and better worst-class recall than the tested alternatives.

## Final local results

| Metric | Random Forest | CNN |
|---|---:|---:|
| Test accuracy | 75.06% | 77.37% |
| Macro precision | 75.57% | 76.59% |
| Macro recall | 73.97% | 76.61% |
| Macro F1 | 74.06% | 76.20% |
| Worst-class recall | 42.86% | 53.06% |
| Made-basket precision | 63.86% | 69.05% |
| Made-basket recall | 79.10% | 86.57% |
| Prediction time | 0.1665 ms | 0.3809 ms |
| Model size | 8822 KB | 3408 KB |

### Recall by class

| Class | Random Forest | CNN |
|---|---:|---:|
| Ball | 95.31% | 98.44% |
| Hoop | 71.00% | 78.00% |
| Made basket | 79.10% | 86.57% |
| Player | 75.00% | 56.58% |
| Referee | 80.52% | 87.01% |
| Shooting | 42.86% | 53.06% |

The CNN is the preferred model for further development. Random Forest is faster at inference. The principal classification errors involve hoop versus made basket and player versus shooting. Timing measurements are hardware-dependent.

## Quality gates

Stages 1–5 passed their local quality gates. Both classifiers failed the original requirements of 85% test accuracy and 75% minimum per-class recall. These thresholds were retained rather than lowered to obtain a passing result. Demo Day was successfully generated locally. The prototype is functional but does not meet its deployment targets.

## Installation and execution

```powershell
git clone https://github.com/Raven-31049/nba-shot-verifier.git
cd nba-shot-verifier
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-cnn.txt
python run_pipeline.py
```

The local runner stops at the failed Random Forest gate. Run the remaining stages separately:

```powershell
python 6_neural-network/neural_network.py
python 7_demo-day/demo_day.py
Start-Process .\build\demo_day\index.html
```

To rerun from feature extraction:

```powershell
python run_pipeline.py --from extracting
```

Place a new demonstration image in `images_for_analyzing/` (separate from training images). The current example is `nba_test.jpg`. On this example, Random Forest predicted made basket with 21.8% confidence, while the CNN predicted hoop with approximately 100% confidence. Confidence alone does not establish correctness.

## Repository structure

```text
1_digital-data/       Dataset preparation
2_cleaning/           Noise reduction
3_improving/          Contrast enhancement
4_segmenting/         Segmentation
5_extracting/         Feature extraction
6_random-forest/      Random Forest classifier
6_neural-network/     CNN classifier
7_demo-day/           Final report
images_for_training/  Six class folders
images_for_analyzing/ Demonstration image
stages/               Shared pipeline utilities
tools/                Dataset preparation and template utilities
.github/workflows/    GitHub Actions
run_pipeline.py       Local pipeline runner
```

Each stage contains an `action.yaml`, Python implementation and README. Generated reports and visual comparisons are stored under `build/`. GitHub Actions supports manual workflow dispatch; Demo Day is designed to collect available reports even when classification gates fail. Final remote workflow status should be checked in the Actions tab.

## Limitations and future work

The models classify individual cropped images, not full video sequences. There is no dedicated missed-shot class or ball tracking. Repeated configuration experiments used the same test split, so an independent evaluation dataset is needed. The system is not ready for real-money betting decisions.

Future work includes collecting more diverse footage, detecting objects in complete frames, tracking ball trajectories, adding made/missed-shot labels, verifying hoop crossings over time and independently validating complete shot sequences.

## Acknowledgements

Developed for the LA0666 Computer Vision course at RTU Liepāja Academy.

- Original educational pipeline: [DreamEmulator/rtu-computer-vision](https://github.com/DreamEmulator/rtu-computer-vision).
- Dataset: Basket Recognition, Roboflow Universe (COCO format).

The original template's general-purpose utilities and tutorials are retained as educational resources.
