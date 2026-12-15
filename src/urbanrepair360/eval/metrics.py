PRIMARY_CLASSIFICATION = "macro_f1"
PRIMARY_SEGMENTATION = ("miou", "boundary_f1")
PRIMARY_SEVERITY = ("quadratic_weighted_kappa", "level4_recall")
PRIMARY_SAFETY = ("conformal_coverage", "prediction_set_size")
PRIMARY_OPS = ("duplicate_precision", "unresolved_recall")
DO_NOT_OPTIMIZE = "accuracy"
