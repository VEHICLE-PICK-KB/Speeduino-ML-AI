# Speeduino ML project source register

Last update: 30 November 2026.

Working source register for the Applied Machine Learning project.

## 1. Technical specification

### SRC-001 — MLG binary file format

- **Author:** Philip Tobin.
- **Organisation:** EFI Analytics.
- **Title:** Binary MLG Logging (MLVLG) file format specification.
- **Version:** Format version 2; document revision 0.94, 8 August 2022.
- **Type:** Primary technical specification, not a peer-reviewed research paper.
- **URL:** https://www.efianalytics.com/TunerStudio/docs/MLG_Binary_LogFormat_2.0.pdf
- **Accessed:** 16 November 2026.
- **Status:** Consulted; used to verify the converter V2 changes.

**Use in the project:** Explain the MLG-to-CSV conversion in Methodology: header parsing, field definitions, big-endian byte order, value scaling, measurement blocks, marker blocks and checksum validation.

**Relevant sections and details:**

- Header; Logger Field — scalar: field names, units, types and scaling. DisplayValue = (rawValue + transform) × scale.
- Section 2.2.1.1, Type: Logger Field Data: type 0 measurement block; four prefix bytes, field payload and one checksum byte. Checksum is the sum of payload bytes modulo 256.
- Section 2.2.1.2, Type: Marker: type 1 marker; four prefix bytes and a 50-byte comment, totalling 54 bytes.
- For the project logs, the measurement payload is 91 bytes, so a complete measurement block occupies 96 bytes.

**Draft IEEE entry (number assigned later):**

P. Tobin, “Binary MLG Logging (MLVLG) file format specification,” EFI Analytics, format ver. 2, rev. 0.94, Aug. 8, 2022. Accessed: Nov. 16, 2026. [Online]. Available: https://www.efianalytics.com/TunerStudio/docs/MLG_Binary_LogFormat_2.0.pdf

## 2. Engine research and reading candidates

### Core engine-theory and scope sources

| ID | Verified publication | Reading leads and possible use | Limits |
| --- | --- | --- | --- |
| SRC-002 | E. Galloni, G. Fontana and S. Staccone, “Numerical and experimental characterization of knock occurrence in a turbo-charged spark-ignition engine,” *Energy Conversion and Management*, vol. 85, pp. 417-424, 2014. [DOI](https://doi.org/10.1016/j.enconman.2014.05.054). Supplied as Knock1.pdf. | PDF pp. 1-3, introduction and experimental analysis/Table 2. Motivate RPM, MAP/load, mixture and timing. Low-speed/high-load context is discussed. | Measured cylinder-pressure knock. Different engine and operating points. No transferable M30 thresholds or proof that five ECU inputs are sufficient. |
| SRC-003 | Z. Wang, H. Liu and R. D. Reitz, “Knocking combustion in spark-ignition engines,” *Progress in Energy and Combustion Science*, vol. 61, pp. 78-112, 2017. [DOI](https://doi.org/10.1016/j.pecs.2017.03.004). | Section 2 for conventional knock. Section 5.1.1, PDF pp. 24-25 (printed pp. 101-102), for retard, fuel quality and enrichment. Main physics background. | Review covers conventional knock, preignition and super-knock. |
| SRC-004 | M. Hosseini and I. Chitsaz, “Knock probability determination in a turbocharged gasoline engine through exhaust gas temperature and artificial neural network,” *Applied Thermal Engineering*, vol. 225, article 120217, 2023. [DOI](https://doi.org/10.1016/j.applthermaleng.2023.120217). | PDF pp. 3-5 for sensors, reference method and synchronisation. P. 8 for removal-based sensor analysis. pp. 9-11 for conditional relationships. Supports considering RPM/MAP/timing and ordinary ECU measurements. | Uses knock-sensor labels and added EGT. The project data has neither equivalent ground truth nor that input set. EGT can reflect spark retard after knock, so reported recognition is not direct proof of advance prediction. Sensor effects are conditional and engine-specific. |
| SRC-005 | V. Mittal, “A Review of Recent Advancements in Knock Detection in Spark Ignition Engines,” *Signals*, vol. 5, pp. 165-180, 2024. [DOI](https://doi.org/10.3390/signals5010009). | Sections 3.4.1-3.4.2, PDF p. 12. discussion, p. 13. Position ordinary-sensor approaches against pressure/vibration measurements and explain our limitations. | Prefer original studies for their individual findings. |

### Supporting papers reviewed. Use only where needed

| ID | Verified publication | Possible role and limitation |
| --- | --- | --- |
| SRC-006 | M. Hosseini and I. Chitsaz, “Knock probability determination employing convolutional neural network and IGTD algorithm,” *Energy*, vol. 284, article 129282, 2023. [DOI](https://doi.org/10.1016/j.energy.2023.129282). | PDF p. 3: sensor data, interpolation and knock-sensor target, pp. 9-12: history and operating-condition analysis. A lead for temporal context. Model-output probability history differs from raw ECU history. Similar road-test descriptions to SRC-004. |
| SRC-007 | A. B. Ofner, A. Kefalas, S. Posch and B. C. Geiger, “Knock Detection in Combustion Engine Time Series Using a Theory-Guided 1-D Convolutional Neural Network Approach,” *IEEE/ASME Transactions on Mechatronics*, vol. 27, no. 5, pp. 4101-4111, 2022. [DOI](https://doi.org/10.1109/TMECH.2022.3144832). | PDF p. 3 describes pressure data and expert labels, p. 10 discusses findings and generalisation. Motivate theory-informed design and the distinction between detection and future prediction. Does not justify copying CNN architecture into this project. |
| SRC-008 | J. Park, S. Shin, S. Oh, S. Lee, W. Shin and K. Min, “Knock Onset Determination with 1D CNN Using Random Search Hyperparameter Optimization and Data Augmentation in SI Engine,” *International Journal of Automotive Technology*, vol. 24, no. 5, pp. 1395-1410, 2023. [DOI](https://doi.org/10.1007/s12239-023-0113-7). | PDF p. 14: data coverage, augmentation, generalisation and experimental limitations. Pressure-window augmentation for onset localization differs from the synthetic sensor disturbances. |
| SRC-009 | H. Tajima, T. Tomidokoro and T. Yokomori, “Deep Learning for Knock Occurrence Prediction in SI Engines,” *Energies*, vol. 15, article 9315, 2022. [DOI](https://doi.org/10.3390/en15249315). | Abstract and PDF p. 12: class imbalance, precision/recall and temporal-input tests. Pressure-history task with measured labels. Previous-cycle history did not improve their accuracy. Temporal features may not always help. |
| SRC-010 | S. Cho, J. Park, C. Song, S. Oh, S. Lee, M. Kim and K. Min, “Prediction Modeling and Analysis of Knocking Combustion using an Improved 0D RGF Model and Supervised Deep Learning,” *Energies*, vol. 12, article 844, 2019. [DOI](https://doi.org/10.3390/en12050844). | PDF pp. 21-22: interaction of combustion state, onset and intensity. Supports careful physical interpretation. Detailed residual-gas/ignition-delay modelling is outside this project's scope. |

## 3. Machine-learning and augmentation sources

### SRC-011 — Alexander Jung: Machine Learning: The Basics

- **Author:** Alexander Jung.
- **Publication:** *Machine Learning: The Basics*, Springer, Singapore, 2022. The linked author manuscript explicitly requests this book citation.
- **Type / provenance:** Academic textbook. Teacher-recommended supplementary material. Openly available author manuscript.
- **Status:** Selected passages checked on 29 November.
- **Relevant sections:** 3.6 Logistic Regression. 3.10 Decision Trees. Discussion of bagging/random forests around PDF page 182. Confirm page numbering in the version cited.
- **Supported claims:** Logistic regression uses a linear scoring hypothesis in the chosen feature representation. Section 3.10 directly contrasts the geometry of linear classifiers with the flexible nonlinear maps represented by decision trees. The ensemble discussion explains combining predictions of multiple trees.
- **Project use:** Theoretical explanation of why a single linear boundary may struggle with the project's load-gated mixture/temperature/timing rules, and why tree-based partitions are plausible.
- **Limits:** Nonlinear feature transformations can make logistic regression more expressive, this was not explored in the scope.

### SRC-012 — Jake VanderPlas: Python Data Science Handbook

- **Author:** Jake VanderPlas.
- **Title / publisher:** *Python Data Science Handbook*, O'Reilly Media. Record the edition/year corresponding to the web except before final citation.
- **Book website:** https://jakevdp.github.io/PythonDataScienceHandbook/
- **Specific checked chapter:** https://jakevdp.github.io/PythonDataScienceHandbook/05.08-random-forests.html
- **Type / provenance:** Technical textbook and author-hosted worked examples. Teacher-recommended supplementary material.
- **Status:** Decision Trees and Random Forests chapter inspected on 29 November. Selected linear-regression material also inspected.
- **Supported claims / use:** Decision trees as sequential feature tests. Overfitting and combining trees in ensembles. Direct RandomForestClassifier examples as implementation support.
- **Important distinction:** https://jakevdp.github.io/PythonDataScienceHandbook/05.06-linear-regression.html concerns ordinary linear regression, not our LogisticRegression classifier.
- **Limits:**

### SRC-013 — Practical Statistics for Data Scientists

- **Teacher-provided publisher link:** https://www.oreilly.com/library/view/practical-statistics-for/9781491952955/
- **Type:** Statistics/data-science textbook. Teacher-recommended candidate.
- **Status:** Publisher landing page accessed on 29 November.
- **Potential use:** Classification, logistic regression, metrics and statistical interpretation, subject to chapter verification.
- **Access:** Full-text access not confirmed. Trial availability maybe.
- **Limit:** Not openable.

### SRC-014 — DataCamp: An Introduction to Statistical Machine Learning

- **URL:** https://www.datacamp.com/tutorial/unveiling-the-magic-of-statistical-machine-learning
- **Type:** Educational web tutorial, not a peer-reviewed research paper.
- **Status:** Page opened on 29 November.
- **Potential use:** Accessible orientation to statistical machine learning.
- **Limit:** Prefer Jung or an academic statistical-learning textbook for formal model-structure claims. Do not count this as independent scientific confirmation of the model comparison.

### SRC-015 — James et al.: An Introduction to Statistical Learning

- **Authors:** Gareth James, Daniela Witten, Trevor Hastie and Robert Tibshirani.
- **Publication:** *An Introduction to Statistical Learning: with Applications in R*, 2nd ed., Springer, 2021.
- **Author/book website:** https://www.statlearning.com/
- **Tritonia collection record:** https://finna.fi/Record/tria.382883
- **Type:** Academic textbook.
- **Status:** Official book website and Tritonia/Finna bibliographic record checked. Selected indexed passages consulted.
- **Reading leads:** Section 4.3 logistic regression; chapter 8 tree-based methods, including trees versus linear models and random forests.
- **Use:** Linear decision boundaries, differences between tree and linear models, ensembles and regularisation.
- **Availability boundary:** Tritonia collection membership confirmed.

### SRC-016 — Hastie, Tibshirani and Friedman: The Elements of Statistical Learning

- **Authors:** Trevor Hastie, Robert Tibshirani and Jerome Friedman.
- **Publication:** *The Elements of Statistical Learning: Data Mining, Inference, and Prediction*, 2nd ed., Springer, 2009.
- **DOI:** https://doi.org/10.1007/978-0-387-84858-7
- **Tritonia collection record:** https://www.finna.fi/Record/tria.379186
- **Type:** Academic textbook.
- **Status:** Bibliographic record checked.
- **Reading leads:** Section 4.4 Logistic Regression. Chapter 15 Random Forests.
- **Use:** More detailed alternative theory source if needed.
- **Availability boundary:** Tritonia collection membership confirmed.

### SRC-017 — Leo Breiman: Random Forests

- **Publication:** L. Breiman, “Random Forests,” *Machine Learning*, vol. 45, pp. 5–32, 2001.
- **DOI:** https://doi.org/10.1023/A:1010933404324
- **Open author-hosted manuscript:** https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf
- **Type:** Peer-reviewed original method paper.
- **Status:** Abstract and opening theoretical/method sections checked on 29 November.
- **Supported claims:** Forests combine tree predictors with randomisation. Generalisation is related to individual-tree strength and dependence between trees.
- **Use:** Original research basis for the forest family, complementing Jung/VanderPlas.
- **Limits:** Do not turn statements about convergence as the number of trees grows into a blanket claim that forests cannot overfit. Our depth experiment is our own empirical result.

### SRC-018 — Iwana and Uchida: Time-series augmentation comparison

- **Authors:** B. K. Iwana and S. Uchida.
- **Publication:** “An empirical survey of data augmentation for time series classification with neural networks,” *PLOS ONE*, vol. 16, no. 7, e0254841, 2021.
- **DOI:** https://doi.org/10.1371/journal.pone.0254841
- **Type:** Empirical research paper.
- **Review recorded:** 26–27 November 2026. Title, authors, year, volume, issue and article number were checked against the PLOS publication.
- **Relevant topics:** Jittering, scaling and time warping, effects depend on the dataset and model.
- **Possible use:** Explain time-series augmentation choices and their limits.
- **Limits:** Neural-network benchmark results do not establish effectiveness for this engine dataset or classical classifiers.

### SRC-019 — Wen et al.: Time-series augmentation survey

- **Authors:** Q. Wen et al.; check the complete author list when creating the final bibliography entry.
- **Publication:** “Time Series Data Augmentation for Deep Learning: A Survey,” *IJCAI*, pp. 4653–4660, 2021.
- **DOI:** https://doi.org/10.24963/ijcai.2021/631
- **Proceedings record:** https://ijcai.org/proceedings/2021/631
- **Full text:** https://ijcai.org/proceedings/2021/0631.pdf
- **Type:** Research survey.
- **Review recorded:** 26–27 November 2026. Title, author list, year, page range and DOI were checked against the proceedings entry.
- **Relevant topics:** Temporal dependencies, multivariate dynamics and task-dependent validity.
- **Possible use:** Frame possible augmentation method and its limitations.
- **Limits:** Surveyed deep-learning methods are not direct evidence for this engine dataset or the implemented classifiers.

## 4. Official implementation documentation

These references explain software behaviour.

### DOC-001 — Python ElementTree

- **URL:** https://docs.python.org/3/library/xml.etree.elementtree.html
- **Use:** ET.parse, getroot, XML tags/attributes and MSQ array reading.
- **Recorded dates:** 28 Nov 2026.
- **Status:** API behaviour checked.

### DOC-002 — NumPy interp

- **URL:** https://numpy.org/doc/stable/reference/generated/numpy.interp.html
- **Use:** Piecewise linear 1D interpolation and endpoint behaviour, RPM-then-MAP lookup combines these operations.
- **Recorded dates:** 28 Nov 2026.
- **Status:** API behaviour checked.

### DOC-003 — NumPy clip

- **URL:** https://numpy.org/doc/stable/reference/generated/numpy.clip.html
- **Use:** Clipping to specified bounds.
- **Recorded dates:** 28 Nov 2026.
- **Status:** API behaviour checked.

### DOC-004 — pandas GroupBy guide

- **URL:** https://pandas.pydata.org/docs/user_guide/groupby.html
- **Use:** Per-column mean aggregation and max for binary DFCO. Aggregation with min, max and count.
- **Recorded dates:** 28 Nov 2026; 23 Nov 2026.
- **Status:** API behaviour checked.

### DOC-005 — LogisticRegression

- **URL:** https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html
- **Use:** Logistic classifier, max_iter and class_weight.
- **Recorded dates:** 29 Nov 2026.
- **Status:** Checked during implementation.

### DOC-006 — RandomForestClassifier

- **URL:** https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html
- **Use:** Forest estimator, max_depth, min_samples_leaf, class_weight and random_state.
- **Recorded dates:** 29 Nov 2026.
- **Status:** Checked during implementation.

### DOC-007 — scikit-learn common pitfalls

- **URL:** https://scikit-learn.org/stable/common_pitfalls.html
- **Use:** Fit preprocessing on training data only, leakage prevention and pipelines.
- **Recorded dates:** 29 Nov 2026.
- **Status:** Checked during implementation.

### DOC-008 — scikit-learn evaluation

- **URL:** https://scikit-learn.org/stable/modules/model_evaluation.html
- **Use:** Accuracy, precision, recall, F1, kappa and confusion matrices.
- **Recorded dates:** 29 Nov 2026.
- **Status:** Reference supplied, exact APIs to check before use.

### DOC-009 —pandas documentation

- **URL:** https://pandas.pydata.org/docs/
- **Use:** CSV reading, DataFrames, missing values, indexing and summaries.
- **Recorded dates:** 22 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-010 — DataFrame.plot

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.plot.html
- **Use:** Time-series plots.
- **Recorded dates:** 22 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-011 — Matplotlib documentation

- **URL:** https://matplotlib.org/stable/
- **Use:** Displaying, formatting and saving figures.
- **Recorded dates:** 22 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-012 — Pyplot reference

- **URL:** https://matplotlib.org/stable/api/pyplot_summary.html
- **Use:** Pyplot functions.
- **Recorded dates:** 22 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-013 — Series.diff

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.Series.diff.html
- **Use:** Time differences
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-014 — Series.cumsum

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.Series.cumsum.html
- **Use:** Segment numbering
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-015 — DataFrame.groupby

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.groupby.html
- **Use:** Grouping by file or segment grouping measurements by segment and timestamp
- **Recorded dates:** 23 Nov 2026; 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-016 — pandas.concat

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.concat.html
- **Use:** Combining tables for EDA
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-017 — DataFrame.describe

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.describe.html
- **Use:** Counts, mean, standard deviation and quantiles
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-018 — DataFrame.hist

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.hist.html
- **Use:** Histograms, bins and layout
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-019 — DataFrame.loc

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.loc.html
- **Use:** Selecting review rows and columns
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-020 — DataFrame.nlargest

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.nlargest.html
- **Use:** Largest measurement rows
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-021 — DataFrame.nsmallest

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.nsmallest.html
- **Use:** Smallest measurement rows
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-022 — pyplot.tight_layout

- **URL:** https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.tight_layout.html
- **Use:** Plot spacing
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-023 — dict.fromkeys

- **URL:** https://docs.python.org/3/library/stdtypes.html#dict.fromkeys
- **Use:** Removing repeated names from a column list
- **Recorded dates:** 23 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-024 — pandas DataFrame.iloc

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.iloc.html
- **Use:** Selecting a row by its integer position, iloc[0] selects the first matching event definition
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-025 — pandas SeriesGroupBy.diff

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.api.typing.SeriesGroupBy.diff.html
- **Use:** Consecutive differences within each segment
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-026 — scipy.stats.normaltest

- **URL:** https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.normaltest.html
- **Use:** D'Agostino-Pearson normality test using skewness and kurtosis
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-027 — pandas DataFrame.duplicated

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.duplicated.html
- **Use:** Counting additional rows with equal segment and time
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-028 — pandas DataFrame.to_csv

- **URL:** https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_csv.html
- **Use:** Saving processed data and variations without a DataFrame index
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-029 — matplotlib.pyplot.subplots

- **URL:** https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.subplots.html
- **Use:** Figure and axes creation, shared time axis
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

### DOC-030 — Python zip

- **URL:** https://docs.python.org/3/library/functions.html#zip
- **Use:** Pairing axes with sensor names in the plotting loop
- **Recorded dates:** 26–27 Nov 2026.
- **Status:** Recorded implementation reference.

## 6. Writing and assignment guidance

### GUIDE-001 — University of Vaasa writing guidelines

- **Organisation:** University of Vaasa.
- **Title:** Writing Guidelines.
- **URL:** https://www.uwasa.fi/en/students/writing-guidelines-and-plagiarism-detection/writing-guidelines
- **Accessed:** 16 November 2026.
- **Status:** Consulted for report presentation and source use.
- **Use:** Report layout, figures, captions, references, accessibility and disclosure of AI use.

## 7. Project evidence and choices, separate from published sources

### Data and calibration

- `CurrentTune.msq` is the project calibration and was confirmed as applicable to all logs. The generator reads RPM/MAP ignition-map data and the IAT-retard curve.
- Original logs/CSVs, `keep_windows.csv`, `pull_windows.csv`, code versions, saved EDA outputs, processed-data checks and manual MegaLogViewer review are project evidence. They support dataset-specific choices.
- RPM rate is calculated from consecutive retained measurements within the same segment using actual time differences.
- The operating-profile offsets (−300 rpm and +8 kPa), 35% RPM-offset smoothing budget, MAP > 40 kPa / TPS ≥ 5 % generation conditions, scenario magnitudes, ramp times, RPM > 600 preprocessing filter and one-second segmentation gap are project choices. These shouldn't be attributed to reviewed papers.
- Current time-scale factors: 0.80, 0.90, 1.05, 1.10 and 1.15. The 26–27 November register recorded an earlier set of 0.90, 0.95, 1.05, 1.10 and 1.15. Both sets are experimental choices.
- Neither the recorded V2 nor V3 maximum IAT reaches the calibration's first nonzero IAT-retard region above 82 °C.

## 8. Checks to complete when writing

1. Select the sources actually needed for each claim.
2. Recheck exact passages, printed versus PDF page numbers, editions and experimental conditions before quoting or making claims.
3. Keep source findings, interpretations and project choices clearly separate. Software documentation supports implementation behaviour, engine studies support the physical relationships actually examined.
4. Verify incomplete textbook bibliographic details and full-text access where needed.

## 9. New-source entry template

### SRC-XXX — Short title

- **Authors / organisation:**
- **Title:**
- **Year / edition / version:**
- **Publication / DOI / URL:**
- **Accessed:**
- **Type:**
- **Review status:**
- **Exact section / page / figure:**
- **Claim or implementation decision supported:**
- **Limits:**
- **Draft IEEE entry:**
