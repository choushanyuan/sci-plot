# -*- coding: utf-8 -*-
"""Deterministic synthetic demo datasets for every supported data kind.

All datasets are synthetic (no copyrighted source data). Real biological/clinical
flavors are used so labels look natural in previews (gene symbols, cell types,
treatment arms, soil factors, chr1..chr22 positions, etc.).
"""
from __future__ import annotations

from typing import Optional
import numpy as np
import pandas as pd

GENE_SYMBOLS = [
    "TP53", "BRCA1", "BRCA2", "EGFR", "KRAS", "MYC", "PTEN", "RB1", "CDK4", "CDKN2A",
    "IL7R", "CXCR4", "CCL5", "CCR7", "CD8A", "CD4", "FOXP3", "GZMB", "PDCD1", "LAG3",
    "HAVCR2", "TIGIT", "IFNG", "TNF", "IL2", "IL6", "STAT3", "JAK1", "MAPK1", "AKT1",
    "MTOR", "PIK3CA", "BCL2", "BAX", "CASP3", "VIM", "CDH1", "CDH2", "FN1", "COL1A1",
    "MKI67", "PCNA", "TOP2A", "HIF1A", "VEGFA", "ANGPT2", "GRIK2", "SLC7A11", "GPX4", "NFE2L2",
]


def make_demo_data(kind: str, seed: Optional[int] = None, n: int | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed if seed is not None else _kind_seed(kind))
    k = kind.lower()

    if k == "xy":
        m = int(n or 120)
        x = rng.normal(10, 2.5, m)
        y = 0.85 * x + rng.normal(0, 1.4, m) + 4.0
        labels = [f"P{i+1:03d}" for i in range(m)]
        return pd.DataFrame({"x": np.round(x, 3), "y": np.round(y, 3), "z": np.round(rng.lognormal(3, 0.5, m), 2), "label": labels})

    if k == "xy_group":
        m_per = int(n or 40)
        gs = ["Group A", "Group B", "Group C", "Group D"][:4]
        rows = []
        for gi, g in enumerate(gs):
            x = rng.normal(5 + gi * 1.6, 1.3, m_per)
            y = (0.6 + 0.18 * gi) * x + rng.normal(0, 1.0, m_per) + gi * 1.2
            for xi, yi in zip(x, y):
                rows.append((xi, yi, rng.lognormal(3.0, 0.45), g))
        df = pd.DataFrame(rows, columns=["x", "y", "z", "group"])
        df["label"] = [f"S{i+1}" for i in range(len(df))]
        return df

    if k == "xy_repel":
        m = int(n or 90)
        x = rng.normal(0, 1.5, m)
        y = rng.normal(0, 1.5, m)
        # create a few clusters of close points to show label repel
        for cx, cy in [(2.5, 2.5), (-2.5, 2.2), (2.2, -2.4)]:
            for _ in range(8):
                x = np.append(x, cx + rng.normal(0, 0.18))
                y = np.append(y, cy + rng.normal(0, 0.18))
        m = len(x)
        labels = []
        pool = GENE_SYMBOLS + [f"GENE{i}" for i in range(200)]
        for i in range(m):
            labels.append(pool[i % len(pool)] if i < 24 else "")
        return pd.DataFrame({"x": x, "y": y, "label": labels, "z": np.hypot(x, y) + rng.normal(0, 0.3, m)})

    if k == "cat":
        cats = ["CD4 T", "CD8 T", "B cell", "NK", "Mono", "DC", "Neu", "Treg"]
        probs = np.array([0.24, 0.20, 0.14, 0.10, 0.12, 0.07, 0.08, 0.05])
        m = int(n or 600)
        s = rng.choice(cats, size=m, p=probs / probs.sum())
        return pd.DataFrame({"category": s, "value": rng.gamma(2.0, 3.0, m), "group": rng.choice(["Control", "Treat"], m)})

    if k == "cat_value":
        cats = ["Control", "Low dose", "Mid dose", "High dose", "Combo A", "Combo B", "Rescue", "Knockdown", "OE", "Sham"]
        m = int(n or 10)
        cats = cats[:max(3, m)]
        vals = np.array([8.2, 11.5, 15.8, 21.4, 19.2, 24.5, 14.6, 6.4, 28.1, 7.9])[:len(cats)] + rng.normal(0, 0.4, len(cats))
        return pd.DataFrame({
            "category": cats,
            "y": np.round(vals, 2),
            "group": (["Control", "Treatment"] * ((len(cats) + 1) // 2))[:len(cats)],
            "se": np.round(np.linspace(0.5, 1.6, len(cats)), 2),
            "value2": np.round(np.array([40, 52, 61, 70, 64, 78, 55, 38, 85, 42])[:len(cats)], 1),
        })

    if k == "cat_posneg":
        cats = ["Brain", "Lung", "Liver", "Heart", "Kidney", "Colon", "Skin", "Blood", "Spleen", "Muscle", "Adipose", "Pancreas"][:int(n or 12)]
        vals = rng.uniform(-35, 40, len(cats))
        vals = vals + np.sign(vals) * 8
        return pd.DataFrame({"category": cats, "y": np.round(vals, 2), "group": np.where(vals >= 0, "Upregulated", "Downregulated")})

    if k == "group_value":
        gs = ["Control", "Treat A", "Treat B", "Treat C"]
        means = [10.0, 14.2, 12.1, 17.5]
        sds = [2.0, 2.6, 2.1, 3.0]
        per = int(n or 30)
        rows = []
        for g, mu, sd in zip(gs, means, sds):
            vals = rng.normal(mu, sd, per)
            for v in vals:
                rows.append((g, v, rng.choice(["Male", "Female"]), rng.choice(["Rep1", "Rep2"])))
        df = pd.DataFrame(rows, columns=["group", "y", "subgroup", "batch"])
        df["subject"] = [f"S{i+1:03d}" for i in range(len(df))]
        return df

    if k == "paired":
        per = int(n or 25)
        subj = np.arange(per)
        base = rng.normal(20, 3.5, per)
        eff = rng.normal(4.5, 1.5, per) * (1.0 if seed != 99 else -1.0)
        df = pd.DataFrame({
            "subject": [f"P{i+1:02d}" for i in range(per)] * 2,
            "group": ["Control"] * per + ["Treated"] * per,
            "y": np.concatenate([base, base + eff + rng.normal(0, 1.2, per)]),
        })
        return df

    if k == "time":
        t = np.linspace(0, 24, int(n or 25))
        gs = ["Group A", "Group B", "Group C", "Group D"]
        rows = []
        for gi, g in enumerate(gs):
            curve = (4 + gi * 2.0) * (1 - np.exp(-t / (6 + gi * 1.5))) + 2 * np.sin(t / 3.0 + gi)
            for ti, c in zip(t, curve):
                for rep in range(4):
                    val = c + rng.normal(0, 0.9)
                    rows.append((ti, val, g))
        return pd.DataFrame(rows, columns=["time", "y", "group"])

    if k == "time_series":
        dates = pd.date_range("2022-01-01", periods=int(n or 180), freq="D")
        base = np.cumsum(rng.normal(0.1, 1.0, len(dates))) + 50
        seasonal = 5 * np.sin(np.arange(len(dates)) / 14.0)
        return pd.DataFrame({"date": dates, "y": base + seasonal, "value": base + seasonal, "group": rng.choice(["Site 1", "Site 2"], len(dates))})

    if k == "trajectory":
        t = np.linspace(0, 10, int(n or 60))
        x = 2 * np.sin(t * 0.7) + 0.3 * t + rng.normal(0, 0.12, len(t))
        y = np.cos(t * 0.6) * 3 + rng.normal(0, 0.15, len(t))
        return pd.DataFrame({"x": x, "y": y, "t": t, "label": [f"t{i:.0f}" if i % 10 == 0 else "" for i in range(len(t))]})

    if k == "multi_num":
        m = int(n or 60)
        # 3 clusters in 5D correlated space
        labels = rng.choice(["Cluster 1", "Cluster 2", "Cluster 3"], m, p=[0.35, 0.35, 0.30])
        mus = np.array([[0, 0, 0, 0, 0], [3, 3, -1, 2, 1], [-3, 2, 2, -2, 3]], dtype=float)
        cov = np.array([
            [1.2, 0.8, 0.3, -0.4, 0.5],
            [0.8, 1.3, 0.4, -0.3, 0.6],
            [0.3, 0.4, 1.1, 0.5, -0.2],
            [-0.4, -0.3, 0.5, 1.2, 0.2],
            [0.5, 0.6, -0.2, 0.2, 1.4],
        ])
        X = np.vstack([rng.multivariate_normal(mus[i], cov, (labels == f"Cluster {i+1}").sum()) for i in range(3)])
        # restore labels aligned with X
        lbl_aligned = sum([([f"Cluster {i+1}"] * int((labels == f"Cluster {i+1}").sum())) for i in range(3)], [])
        cols = ["Height", "Weight", "BMI", "SBP", "Glucose"]
        df = pd.DataFrame(np.round(X * np.array([10, 15, 3, 12, 15]) + np.array([165, 65, 23, 120, 95]), 1), columns=cols)
        df["group"] = lbl_aligned
        return df

    if k == "pca":
        m = int(n or 60)
        n_feat = 12
        true_group = np.repeat(["Treatment A", "Treatment B", "Control"], m // 3)
        load = rng.normal(0, 0.8, (3, n_feat))
        scores_lat = np.vstack([rng.normal(0, 1, (sum(true_group == g), 3)) * np.array([2.8, 1.8, 1.0]) + shift
                               for g, shift in zip(["Treatment A", "Treatment B", "Control"], [[3, 0.5, 0], [-3, 0.5, 0], [0, -3, 0]])])
        X = scores_lat @ load + rng.normal(0, 0.7, (m, n_feat))
        feat_names = [f"Metabolite_{i+1:02d}" for i in range(n_feat)]
        df = pd.DataFrame(np.round(X, 3), columns=feat_names)
        df["group"] = np.concatenate([np.repeat(g, sum(true_group == g)) for g in ["Treatment A", "Treatment B", "Control"]])
        return df

    if k == "matrix":
        nr = int(n or 18)
        nc = 12
        # block structure so clustering looks compelling
        r_blocks = np.repeat([0, 1, 2], [nr // 3, nr // 3, nr - 2 * (nr // 3)])
        c_blocks = np.repeat([0, 1, 2], 4)
        mu = np.array([[2.0, -0.5, -1.5], [-0.8, 2.2, 0.2], [-1.2, 0.5, 2.1]])
        M = np.zeros((nr, nc))
        for i in range(nr):
            for j in range(nc):
                M[i, j] = mu[r_blocks[i], c_blocks[j]] + rng.normal(0, 0.45)
        df = pd.DataFrame(np.round(M, 2), index=[f"Gene_{i+1:02d}" for i in range(nr)],
                          columns=[f"S{j+1:02d}" for j in range(nc)])
        return df

    if k == "corr_square":
        nr = int(n or 14)
        X = rng.multivariate_normal(np.zeros(nr), _spd_corr_matrix(nr, rng), size=120)
        cols = [f"F{i+1:02d}" for i in range(nr)]
        return pd.DataFrame(np.corrcoef(X, rowvar=False), columns=cols, index=cols)

    if k == "volcano":
        m = int(n or 1800)
        fc = rng.normal(0, 0.65, m)
        # add DE tails
        n_de = m // 7
        idx = rng.choice(m, n_de, replace=False)
        fc[idx] = np.where(rng.random(n_de) > 0.5, 1, -1) * rng.uniform(1.3, 4.2, n_de)
        pval = np.clip(np.exp(-0.9 * (fc * 3.2) ** 2 + rng.normal(0, 0.6, m)), 1e-12, 1.0)
        pval[idx] = np.clip(10 ** (-rng.uniform(2.0, 12.0, n_de)), 1e-15, 0.05)
        order = np.argsort(pval)
        padj = np.empty(m)
        ranked = pval[order] * m / np.arange(1, m + 1)
        ranked = np.minimum.accumulate(ranked[::-1])[::-1]
        padj[order] = np.minimum(ranked, 1.0)
        genes = [f"{GENE_SYMBOLS[i % len(GENE_SYMBOLS)]}" + (f"_{i//len(GENE_SYMBOLS)}" if i >= len(GENE_SYMBOLS) else "")
                 for i in range(m)]
        grp = rng.choice(["Immune", "Metabolism", "Signaling", "Transcription"], m)
        return pd.DataFrame({"gene": genes, "log2FC": np.round(fc, 3), "pvalue": pval, "padj": padj, "group": grp})

    if k == "manhattan":
        chrs = [str(i) for i in range(1, 23)]
        rows = []
        per_chr = int(n or 260)
        lengths_mb = [249, 243, 198, 191, 181, 171, 159, 146, 141, 135, 135, 134, 115, 107, 102, 90, 83, 80, 59, 64, 47, 51]
        hit_snps = {}
        for ci, (ch, L) in enumerate(zip(chrs, lengths_mb)):
            pos = np.sort(rng.uniform(1e6, L * 1e6, per_chr))
            pval = rng.uniform(1e-5, 1.0, per_chr) ** 1.1
            # 5 GWAS loci
            for locus_mb in rng.choice(np.arange(20, int(L) - 20, 25), size=1 if ci < 5 else 0, replace=False):
                mask = np.abs(pos / 1e6 - locus_mb) < 3.0
                pval[mask] = np.minimum(pval[mask], 10 ** (-rng.uniform(5.0, 13.0, mask.sum())))
            for p, pv in zip(pos, pval):
                rs = f"rs{int(rng.integers(100000, 9999999))}"
                rows.append((ch, int(p), float(pv), rs))
        df = pd.DataFrame(rows, columns=["chr", "pos", "pvalue", "snp"])
        return df

    if k == "survival":
        per = int(n or 60)
        rows = []
        for arm, scale in [("Control", 14.0), ("Drug A", 22.0), ("Drug B", 30.0)]:
            t = rng.exponential(scale, per)
            censor = rng.exponential(45.0, per)
            time = np.minimum(t, censor)
            event = (t <= censor).astype(int)
            for ti, ei in zip(time, event):
                rows.append((round(float(ti), 2), int(ei), arm))
        return pd.DataFrame(rows, columns=["time", "event", "group"])

    if k == "forest":
        terms = [
            "Age (per 10 years)", "Male sex", "Smoking history", "BMI ≥ 28 kg/m²",
            "Diabetes", "Hypertension", "Stage II vs I", "Stage III vs I",
            "High lactate", "Treatment B vs A", "Tumor size > 3cm", "LVSI positive",
        ]
        hr = np.array([1.18, 1.32, 1.65, 0.92, 1.24, 1.08, 2.35, 3.80, 1.74, 0.68, 1.46, 1.88])
        hr = hr * rng.lognormal(0, 0.04, len(hr))
        se_log = np.array([0.06, 0.12, 0.14, 0.11, 0.13, 0.08, 0.21, 0.26, 0.18, 0.16, 0.15, 0.24])
        lower = np.exp(np.log(hr) - 1.96 * se_log)
        upper = np.exp(np.log(hr) + 1.96 * se_log)
        z = np.abs(np.log(hr) / se_log)
        p = 2 * (1 - _norm_cdf(z))
        grp = ["Demographic"] * 3 + ["Comorbidity"] * 3 + ["Clinical"] * 3 + ["Treatment"] * 3
        return pd.DataFrame({"term": terms, "hr": np.round(hr, 3), "lower": np.round(lower, 3), "upper": np.round(upper, 3), "pvalue": np.round(p, 4), "group": grp})

    if k == "swimmer":
        per = int(n or 26)
        rows = []
        resp_types = ["CR", "PR", "SD", "PD"]
        for i in range(per):
            r = resp_types[i % 4] if i < 16 else rng.choice(resp_types)
            dur = {"CR": rng.uniform(24, 42), "PR": rng.uniform(14, 30), "SD": rng.uniform(8, 20), "PD": rng.uniform(2, 11)}[r]
            rows.append((f"P{i+1:02d}", 0.0, round(dur, 1), r, "Arm A" if i % 2 == 0 else "Arm B",
                         round(dur * rng.uniform(0.35, 0.8), 1), round(dur * rng.uniform(0.6, 0.95), 1)))
        # sort descending by duration grouped by response order
        df = pd.DataFrame(rows, columns=["patient", "start", "duration", "response", "group", "t_resp", "t_prog"])
        order = df.groupby("response")["duration"].transform("mean")
        df["_o"] = df["response"].map({"CR": 0, "PR": 1, "SD": 2, "PD": 3}) + (-df["duration"]) * 0.001
        df = df.sort_values("_o").drop(columns=["_o"]).reset_index(drop=True)
        return df

    if k == "ternary":
        m = int(n or 90)
        centers = np.array([[0.78, 0.15, 0.07], [0.15, 0.75, 0.10], [0.18, 0.18, 0.64]])
        grp_idx = rng.choice(3, m)
        rows = []
        for gi in grp_idx:
            v = rng.dirichlet(centers[gi] * 18)
            rows.append((v[0] * 100, v[1] * 100, v[2] * 100, f"Group {chr(65+gi)}", rng.uniform(20, 120)))
        return pd.DataFrame(rows, columns=["comp1", "comp2", "comp3", "group", "size"])

    if k == "rank":
        ts = ["2000", "2005", "2010", "2015", "2020", "2025"][:int(n or 6)]
        items = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Theta", "Sigma"]
        cur = np.arange(len(items))
        rows = []
        for ti, t in enumerate(ts):
            # permute a few adjacent ranks each step for realistic bumps
            for _ in range(3):
                k1 = int(rng.integers(0, len(items) - 1))
                cur[k1], cur[k1 + 1] = cur[k1 + 1], cur[k1]
            ranks = np.empty(len(items), dtype=int)
            ranks[cur] = np.arange(1, len(items) + 1)
            for it, r in zip(items, ranks):
                rows.append((t, it, int(r), float(100 - r * 8 + rng.normal(0, 2))))
        return pd.DataFrame(rows, columns=["time", "item", "rank", "value"])

    if k == "sets":
        items = 600
        # 4 organs: Leaf, Stem, Rhizome, Root (matching book's Nature Communications ASE example semantics)
        cols = ["Leaf", "Stem", "Rhizome", "Root"]
        probs = np.array([0.28, 0.24, 0.18, 0.26])
        M = np.zeros((items, 4), dtype=int)
        for i in range(items):
            # 18% shared by all four (book highlights shared-by-all!)
            if rng.random() < 0.18:
                M[i, :] = 1
            else:
                k_pick = int(rng.choice([1, 2, 3], p=[0.5, 0.32, 0.18]))
                sel = rng.choice(4, size=k_pick, replace=False, p=probs / probs.sum())
                M[i, sel] = 1
        df = pd.DataFrame(M, columns=cols)
        df.insert(0, "item", [f"Gene_{i+1:03d}" for i in range(items)])
        return df

    if k == "sankey":
        edges = []
        # Stage 0 -> Stage 1 -> Stage 2 -> Stage 3 DAG
        s0 = [("Standard", 420), ("Targeted", 310), ("Immuno", 270)]
        s1 = {"Standard": [("CR/PR", 170), ("SD", 150), ("PD", 100)],
              "Targeted": [("CR/PR", 180), ("SD", 85), ("PD", 45)],
              "Immuno": [("CR/PR", 120), ("SD", 90), ("PD", 60)]}
        for a, total in s0:
            for b, val in s1[a]:
                edges.append((a, b, val, "Therapy", "Response"))
        s2 = {"CR/PR": [("No relapse", 290), ("Relapse", 180)],
              "SD": [("No relapse", 120), ("Relapse", 205)],
              "PD": [("No relapse", 25), ("Relapse", 180)]}
        for a, targets in s2.items():
            for b, val in targets:
                edges.append((a, b, val, "Response", "Follow-up"))
        for a in ["No relapse", "Relapse"]:
            edges.append((a, "Alive", int(320 if a == "No relapse" else 150), "Follow-up", "Survival"))
            edges.append((a, "Deceased", int(115 if a == "No relapse" else 265), "Follow-up", "Survival"))
        # normalize target survival to match incoming roughly
        df = pd.DataFrame(edges, columns=["source", "target", "value", "source_stage", "target_stage"])
        return df

    if k == "treemap":
        groups = ["Immune response", "Metabolic process", "Signal transduction", "Cell cycle", "Transcription"]
        labels = [
            "T cell activation", "B cell mediated immunity", "NK cell cytotoxicity", "Cytokine signaling", "Antigen presentation", "Interferon response", "Chemotaxis",
            "Fatty acid oxidation", "Glycolysis", "TCA cycle", "Amino acid biosynthesis", "Lipid metabolism", "Oxidative phosphorylation", "Glutathione",
            "MAPK cascade", "PI3K-Akt signaling", "Notch signaling", "Wnt signaling", "JAK-STAT pathway", "mTOR signaling", "Calcium signaling",
            "DNA replication", "Mitosis", "G1/S transition", "Chromatin remodeling", "Spindle assembly",
            "RNA splicing", "rRNA processing", "Transcription initiation", "Histone modification", "mRNA stability", "Polyadenylation",
        ]
        vals = np.concatenate([
            np.array([95, 78, 62, 88, 74, 69, 45]),
            np.array([72, 84, 66, 48, 91, 58, 53]),
            np.array([81, 64, 39, 56, 70, 52, 44]),
            np.array([87, 93, 55, 40, 68]),
            np.array([61, 57, 75, 49, 63, 42]),
        ]) * rng.uniform(0.85, 1.15, 32)
        return pd.DataFrame({"label": labels, "value": np.round(vals, 1), "group": np.repeat(groups, [7, 7, 7, 5, 6])})

    if k == "hierarchy":
        rows = []
        tree = {
            "Lymphoid": {
                "CD4 T": {"Naive": 120, "Memory": 85, "Treg": 40},
                "CD8 T": {"Naive": 95, "Effector": 110, "Exhausted": 55},
                "B cell": {"Naive B": 60, "Memory B": 38, "Plasma": 25},
            },
            "Myeloid": {
                "Monocyte": {"CD14+ Mono": 90, "CD16+ Mono": 30},
                "Macrophage": {"M1-like": 45, "M2-like": 62},
                "DC": {"cDC": 22, "pDC": 15},
            },
            "Stromal": {
                "Fibroblast": {"MyCAF": 70, "iCAF": 48},
                "Endothelial": {"Tip": 35, "Venous": 42},
            },
        }
        for l1, d1 in tree.items():
            for l2, d2 in d1.items():
                for l3, v in d2.items():
                    rows.append((l1, l2, l3, int(v * rng.uniform(0.9, 1.1))))
        return pd.DataFrame(rows, columns=["L1", "L2", "L3", "value"])

    if k == "waffle":
        cats = ["Lymphocytes", "Monocytes", "Neutrophils", "Eosinophils", "Basophils"]
        vals = [34, 22, 28, 11, 5]
        return pd.DataFrame({"category": cats, "value": vals})

    if k == "wordcloud":
        words = [
            "Tumor microenvironment", "CD8 T cell", "Immunotherapy", "Spatial transcriptomics", "Single-cell RNA-seq",
            "Metastasis", "Hypoxia", "Macrophage", "Angiogenesis", "Epigenetics", "Chromatin accessibility",
            "Enhancer", "3D genome", "Hi-C", "Ligand-receptor", "Exosome", "Autophagy", "Ferroptosis",
            "Pyroptosis", "Glycolysis", "Fatty acid", "Mitochondria", "ROS", "Treg", "NK cell",
            "Fibroblast", "Collagen", "Matrix remodeling", "Immune checkpoint", "PD-1", "PD-L1", "CTLA-4",
            "Neoadjuvant", "Biomarker", "Prognosis", "Survival", "Mutation", "Copy number", "Neoantigen",
            "Microbiome", "Metabolomics", "Proteomics", "Pseudotime", "Trajectory", "Stemness", "Plasticity",
            "Lineage tracing", "Organoid", "CRISPR", "Deep learning",
        ][:int(n or 42)]
        freq = np.round(np.exp(rng.normal(3.8, 0.55, len(words))), 1)
        return pd.DataFrame({"word": words, "freq": freq})

    if k == "genes":
        # Syntenic gene arrows across 4 loci/species
        rows = []
        loci = ["Locus 1 (Ref)", "Locus 2 (Spp A)", "Locus 3 (Spp B)", "Locus 4 (Mutant)"]
        gene_names = ["RCN1", "COX10", "BRCA1", "GRIK2", "ANK2", "SLC7A11", "TP53"]
        for li, loc in enumerate(loci):
            pos = 1000.0 + li * 40
            for gi, g in enumerate(gene_names):
                length = rng.uniform(2.5, 7.0) * 100
                strand = "+" if (gi + li) % 3 != 0 else "-"
                if li == 3 and gi == 4:
                    pos += 420  # syntenic gap/deletion
                    continue
                rows.append((loc, g, round(pos), round(pos + length), strand, gi % 4))
                pos += length + rng.uniform(200, 900)
        return pd.DataFrame(rows, columns=["molecule", "gene", "start", "end", "strand", "subgroup"])

    if k == "plasmid":
        total = 10240
        feats = [
            ("Ori", 200, 780, "+", "Origin"),
            ("AmpR promoter", 980, 1180, "+", "Regulatory"),
            ("AmpR", 1180, 2040, "+", "Resistance"),
            ("f1 ori", 2150, 2600, "-", "Origin"),
            ("CMV promoter", 2900, 3500, "+", "Regulatory"),
            ("EGFP", 3520, 4240, "+", "Reporter"),
            ("SV40 polyA", 4280, 4560, "+", "PolyA"),
            ("lac promoter", 4850, 4930, "+", "Regulatory"),
            ("lacZα", 4980, 5340, "+", "Reporter"),
            ("KanR", 5600, 6410, "-", "Resistance"),
            ("pUC ori", 6650, 7400, "+", "Origin"),
            ("T7 promoter", 7680, 7700, "+", "Regulatory"),
            ("MCS", 7760, 7840, "+", "Regulatory"),
            ("SV40 ori", 8100, 8310, "+", "Origin"),
            ("NeoR", 8400, 9210, "+", "Resistance"),
            ("HSV TK polyA", 9300, 9600, "-", "PolyA"),
        ]
        return pd.DataFrame(feats, columns=["feature", "start", "end", "strand", "type"]).assign(total_length=total)

    if k == "flowchart":
        edges = [
            ("Database search\n(n = 12,480)", "After duplicates removed\n(n = 8,210)", "Identified"),
            ("After duplicates removed\n(n = 8,210)", "Full-text assessed\n(n = 462)", "Screening"),
            ("Full-text assessed\n(n = 462)", "Excluded (n = 358)", "Excluded"),
            ("Full-text assessed\n(n = 462)", "Eligible cohorts\n(n = 104)", "Included"),
            ("Eligible cohorts\n(n = 104)", "Final analysis set\n(n = 86)", "Included"),
            ("Final analysis set\n(n = 86)", "Training cohort\n(n = 60)", "Cohort"),
            ("Final analysis set\n(n = 86)", "External validation\n(n = 26)", "Cohort"),
        ]
        # clean flowchart nodes with explicit levels handled by recipe
        simple = [
            ("Assessed for eligibility", "Excluded (n = 3,912)", "Excluded"),
            ("Assessed for eligibility", "Randomized (n = 1,120)", "Enrolled"),
            ("Randomized (n = 1,120)", "Allocated to Group A", "Allocation"),
            ("Randomized (n = 1,120)", "Allocated to Group B", "Allocation"),
            ("Allocated to Group A", "Lost to follow-up (n = 18)", "Lost"),
            ("Allocated to Group B", "Lost to follow-up (n = 22)", "Lost"),
            ("Allocated to Group A", "Analysed (n = 542)", "Analysed"),
            ("Allocated to Group B", "Analysed (n = 538)", "Analysed"),
        ]
        df = pd.DataFrame(simple, columns=["source", "target", "group"])
        return df

    if k == "alluvial":
        n_rows = int(n or 600)
        c1 = rng.choice(["Group A", "Group B", "Group C"], n_rows, p=[0.42, 0.33, 0.25])
        c2 = []
        c3 = []
        for v in c1:
            if v == "Group A":
                v2 = rng.choice(["High", "Mid", "Low"], p=[0.55, 0.30, 0.15])
            elif v == "Group B":
                v2 = rng.choice(["High", "Mid", "Low"], p=[0.25, 0.45, 0.30])
            else:
                v2 = rng.choice(["High", "Mid", "Low"], p=[0.15, 0.30, 0.55])
            c2.append(v2)
            p_res = {"High": [0.65, 0.25, 0.10], "Mid": [0.35, 0.45, 0.20], "Low": [0.15, 0.35, 0.50]}[v2]
            c3.append(rng.choice(["Responder", "Stable", "Progressor"], p=p_res))
        return pd.DataFrame({"Baseline": c1, "Response": c2, "Outcome": c3})

    if k == "chord":
        m = int(n or 6)
        labels = ["B cells", "CD4 T", "CD8 T", "NK cells", "Mono", "DC"][:m]
        if len(labels) < m:
            labels = [f"Type {i+1}" for i in range(m)]
        M = rng.integers(4, 35, size=(m, m)).astype(float)
        for i in range(m):
            M[i, i] = rng.uniform(8, 28)
        return pd.DataFrame(np.round(M, 0), index=labels, columns=labels)

    if k == "mantel":
        n_s = 48
        env_names = ["N", "P", "K", "Ca", "Mg", "S", "Al", "Fe", "Mn", "Zn", "Mo", "Baresoil", "Humdepth", "pH"]
        z = rng.normal(0, 1, (n_s, 4))
        E = np.zeros((n_s, len(env_names)))
        for j in range(len(env_names)):
            w = rng.normal(0, 0.8, 4)
            E[:, j] = z @ w + rng.normal(0, 0.7, n_s)
        E = (E - E.mean(axis=0)) / E.std(axis=0)
        # 3 species subsets correlated with distinct env gradients
        comm_cols = []
        comm_mat = np.zeros((n_s, 12))
        for g in range(3):
            gdir = rng.normal(0, 1, len(env_names))
            score = E @ gdir / np.sqrt(len(env_names))
            for s in range(4):
                col_idx = g * 4 + s
                comm_mat[:, col_idx] = np.exp(score * rng.uniform(0.6, 1.2) + rng.normal(0, 0.5, n_s) + 1.5)
        df = pd.DataFrame(np.round(E, 3), columns=env_names)
        for j in range(12):
            df[f"Spec{j//4+1:02d}_ab{j%4+1}"] = np.round(comm_mat[:, j], 3)
        return df

    if k == "corr_groups":
        # exact column names matching book's 10.20: name, group2, ID, group, Rvalue, Pvalue, p_signif
        names_a = [f"Met_{i+1:02d}" for i in range(16)]
        ids_b = [f"Bac_{j+1:02d}" for j in range(20)]
        ga = ["Group A"] * 8 + ["Group B"] * 8
        gb = ["Cluster I"] * 10 + ["Cluster II"] * 10
        rows = []
        for i, nm in enumerate(names_a):
            for j, id_ in enumerate(ids_b):
                r = rng.uniform(-0.85, 0.85)
                p = float(np.clip(np.exp(-8 * abs(r)) * rng.uniform(0.05, 1.0), 1e-6, 1.0))
                sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
                rows.append((nm, ga[i], id_, gb[j], round(float(r), 3), round(p, 5), sig))
        return pd.DataFrame(rows, columns=["name", "group2", "ID", "group", "Rvalue", "Pvalue", "p_signif"])

    if k == "network":
        # node IDs encode module prefix so modules & hulls work naturally
        mods = ["Mod1", "Mod2", "Mod3", "Mod4"]
        node_list = [f"{m}_g{j+1}" for m in mods for j in range(7)]
        edges = []
        # dense within-module edges + sparse inter-module bridges
        for m in mods:
            m_nodes = [n for n in node_list if n.startswith(m + "_")]
            for i in range(len(m_nodes)):
                for j in range(i + 1, len(m_nodes)):
                    if rng.random() < 0.42:
                        r = rng.uniform(0.3, 0.85) * (1 if rng.random() > 0.2 else -1)
                        edges.append((m_nodes[i], m_nodes[j], round(abs(r), 3), round(r, 3)))
        for _ in range(22):
            a, b = rng.choice(node_list, 2, replace=False)
            if a.split("_")[0] != b.split("_")[0]:
                r = rng.uniform(-0.8, 0.8)
                edges.append((a, b, round(abs(r), 3), round(r, 3)))
        df = pd.DataFrame(edges, columns=["source", "target", "weight", "r"])
        # ligand/receptor/score aliases for CellChat-like inputs
        df["ligand"] = df["source"]
        df["receptor"] = df["target"]
        df["score"] = df["r"]
        return df

    raise ValueError(f"Unknown demo data kind '{kind}'. Call demo_data.list_kinds() for supported kinds.")


def _kind_seed(kind: str) -> int:
    return sum((i + 1) * ord(ch) for i, ch in enumerate(kind)) % 10000 + 13


def _spd_corr_matrix(d: int, rng: np.random.Generator) -> np.ndarray:
    # 3 latent factors -> strictly symmetric positive-definite correlation matrix
    A = rng.normal(0, 1, (d, 3))
    for i in range(d):
        A[i, i % 3] += 2.6
    S = A @ A.T + np.eye(d) * 2.0
    S = (S + S.T) / 2.0
    vals, vecs = np.linalg.eigh(S)
    vals = np.maximum(vals, 0.25)
    S_pd = (vecs * vals) @ vecs.T
    D = np.sqrt(np.diag(S_pd))
    return S_pd / np.outer(D, D)


def _norm_cdf(z: np.ndarray) -> np.ndarray:
    from scipy.special import erf
    return 0.5 * (1.0 + erf(z / np.sqrt(2.0)))


def list_kinds():
    return [
        "xy", "xy_group", "xy_repel", "cat", "cat_value", "cat_posneg", "group_value", "paired",
        "time", "time_series", "trajectory", "multi_num", "pca", "matrix", "corr_square",
        "volcano", "manhattan", "survival", "forest", "swimmer", "ternary", "rank", "sets",
        "sankey", "treemap", "hierarchy", "waffle", "wordcloud", "genes", "plasmid", "flowchart",
        "alluvial", "chord", "mantel", "corr_groups", "network",
    ]
