#!/usr/bin/env python3
"""Build docs/ops/ingredient-queue.csv from real bestseller INCI decks.

Data-derived ingredient queue for TheDose research: sourced from real
product ingredient decks (not model recall), ranked by frequency across
products, emitted as structured CSV, with trivial items flagged so the
research engine can skip them (water, fragrance, colorants, ambiguous
botanicals with poor standardization).

Run from anywhere:
    python3 docs/ops/scripts/build_queue.py

or:
    uv run python docs/ops/scripts/build_queue.py

Extending the corpus: add more (brand, product, [ingredients]) tuples to
the PRODUCTS list below by fetching additional product decks from
incidecoder.com (or equivalent), then re-run this script. The `done`
set is auto-detected from research/*.json so newly researched packets
advance the queue automatically without manual bookkeeping.
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RESEARCH_DIR = REPO_ROOT / "research"
OUT_CSV = REPO_ROOT / "docs" / "ops" / "ingredient-queue.csv"


# ---------------------------------------------------------------------------
# Raw product data: (brand, product, [ingredients in label order])
# Each deck was fetched from incidecoder.com via WebFetch, not model recall.
# ---------------------------------------------------------------------------
PRODUCTS = [
    ("CeraVe", "Moisturizing Cream", [
        "Aqua", "Glycerin", "Cetearyl Alcohol", "Caprylic/Capric Triglyceride",
        "Cetyl Alcohol", "Ceteareth-20", "Petrolatum", "Potassium Phosphate",
        "Ceramide NP", "Ceramide AP", "Ceramide EOP", "Carbomer", "Dimethicone",
        "Behentrimonium Methosulfate", "Sodium Lauroyl Lactylate",
        "Sodium Hyaluronate", "Cholesterol", "Phenoxyethanol", "Disodium EDTA",
        "Dipotassium Phosphate", "Tocopherol", "Phytosphingosine", "Xanthan Gum",
        "Ethylhexylglycerin",
    ]),
    ("CeraVe", "Foaming Facial Cleanser", [
        "Purified Water", "Glycerin", "Behentrimonium Methosulfate",
        "Cetearyl Alcohol", "Ceramide 3", "Ceramide 6 II", "Ceramide 1",
        "Hyaluronic Acid", "Cholesterol", "Polyoxyl 40 Stearate",
        "Glyceryl Monostearate", "Stearyl Alcohol", "Polysorbate 20",
        "Potassium Phosphate", "Dipotassium Phosphate", "Sodium Lauroyl Lactylate",
        "Cetyl Alcohol", "Disodium EDTA", "Phytosphingosine", "Methylparaben",
        "Propylparaben", "Carbomer", "Xanthan Gum",
    ]),
    ("CeraVe", "PM Facial Moisturizing Lotion", [
        "Aqua/Water/Eau", "Glycerin", "Caprylic/Capric Triglyceride", "Niacinamide",
        "Cetearyl Alcohol", "Potassium Phosphate", "Ceramide NP", "Ceramide AP",
        "Ceramide EOP", "Carbomer", "Dimethicone", "Ceteareth-20",
        "Behentrimonium Methosulfate", "Sodium Lauroyl Lactylate", "Sodium Hyaluronate",
        "Cholesterol", "Phenoxyethanol", "Disodium EDTA", "Dipotassium Phosphate",
        "Caprylyl Glycol", "Phytosphingosine", "Xanthan Gum",
        "Polyglyceryl-3 Diisostearate", "Ethylhexylglycerin",
    ]),
    ("The Ordinary", "Niacinamide 10% + Zinc 1%", [
        "Aqua", "Niacinamide", "Pentylene Glycol", "Zinc PCA",
        "Tamarindus Indica Seed Gum", "Carrageenan", "Acacia Senegal Gum",
        "Xanthan Gum", "Cocoyl Proline", "Ethoxydiglycol", "Phenoxyethanol",
        "Chlorphenesin",
    ]),
    ("The Ordinary", "Hyaluronic Acid 2% + B5", [
        "Aqua", "Sodium Hyaluronate", "Pentylene Glycol", "Propanediol",
        "Sodium Hyaluronate Crosspolymer", "Panthenol", "Ahnfeltia Concinna Extract",
        "Glycerin", "Trisodium Ethylenediamine Disuccinate", "Citric Acid",
        "Isoceteth-20", "Ethoxydiglycol", "Ethylhexylglycerin", "Hexylene Glycol",
        "1,2-Hexanediol", "Phenoxyethanol", "Caprylyl Glycol",
    ]),
    ("La Roche-Posay", "Toleriane Double Repair Face Moisturizer", [
        "Aqua/Water (La Roche-Posay Prebiotic Thermal Water)", "Glycerin",
        "Dimethicone", "Hydrogenated Polyisobutene", "Niacinamide",
        "Ammonium Polyacryloyldimethyl Taurate", "Myristyl Myristate",
        "Stearic Acid", "Ceramide NP", "Potassium Cetyl Phosphate", "Isobutane",
        "Glyceryl Stearate SE", "Sodium Hydroxide", "Myristic Acid", "Palmitic Acid",
        "Capryloyl Glycine", "Caprylyl Glycol", "Xanthan Gum", "T-Butyl Alcohol",
        "Acrylonitrile Methyl Methacrylate Vinylidene Chloride Copolymer",
        "Tocopherol",
    ]),
    ("La Roche-Posay", "Cicaplast Baume B5", [
        "Aqua/Water", "Hydrogenated Polyisobutene", "Dimethicone", "Glycerin",
        "Butyrospermum Parkii Butter", "Panthenol", "Butylene Glycol",
        "Aluminum Starch Octenylsuccinate", "Propanediol",
        "Cetyl PEG/PPG-10/1 Dimethicone", "Trihydroxystearin", "Zinc Gluconate",
        "Madecassoside", "Manganese Gluconate", "Magnesium Sulfate",
        "Disodium EDTA", "Copper Gluconate", "Acetylated Glycol Stearate",
        "Polyglyceryl-4 Isostearate", "Sodium Benzoate", "Chlorhexidine Digluconate",
        "CI 77891/Titanium Dioxide",
    ]),
    ("Neutrogena", "Hydro Boost Water Gel", [
        "Water", "Dimethicone", "Glycerin", "Dimethicone/Vinyl Dimethicone Crosspolymer",
        "Phenoxyethanol", "Polyacrylamide", "Cetearyl Olivate", "Sorbitan Olivate",
        "Dimethiconol", "C13-14 Isoparaffin", "Dimethicone Crosspolymer",
        "Chlorphenesin", "Carbomer", "Laureth-7", "Sodium Hyaluronate",
        "Ethylhexylglycerin", "Fragrance", "C12-14 Pareth-12", "Sodium Hydroxide",
        "Blue 1",
    ]),
    ("Paula's Choice", "Skin Perfecting 2% BHA Liquid Exfoliant", [
        "Water (Aqua)", "Methylpropanediol", "Butylene Glycol", "Salicylic Acid",
        "Polysorbate 20", "Camellia Oleifera (Green Tea) Leaf Extract",
        "Sodium Hydroxide", "Tetrasodium EDTA",
    ]),
    ("COSRX", "Advanced Snail 96 Mucin Power Essence", [
        "Snail Secretion Filtrate", "Betaine", "Butylene Glycol", "1,2-Hexanediol",
        "Sodium Polyacrylate", "Phenoxyethanol", "Sodium Hyaluronate", "Allantoin",
        "Ethyl Hexanediol", "Carbomer", "Panthenol", "Arginine",
    ]),
    ("Cetaphil", "Moisturizing Cream", [
        "Water", "Glycerin", "Petrolatum", "Dicaprylyl Ether", "Dimethicone",
        "Glyceryl Stearate", "Cetyl Alcohol", "Prunus Amygdalus Dulcis Oil",
        "PEG-30 Stearate", "Tocopheryl Acetate",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Dimethiconol",
        "Benzyl Alcohol", "Phenoxyethanol",
        "Glyceryl Acrylate/Acrylic Acid Copolymer", "Propylene Glycol",
        "Disodium EDTA", "Sodium Hydroxide",
    ]),
    ("Olay", "Regenerist Micro-Sculpting Cream", [
        "Water", "Glycerin", "Isohexadecane", "Niacinamide", "Isopropyl Isostearate",
        "Aluminum Starch Octenylsuccinate", "Nylon-12", "Dimethicone", "Panthenol",
        "Tocopheryl Acetate", "Sodium Hyaluronate", "Palmitoyl Pentapeptide-4",
        "Camellia Sinensis Leaf Extract", "Aloe Barbadensis Leaf Juice", "Allantoin",
        "Stearyl Alcohol", "Polyethylene", "Cetyl Alcohol", "Sodium Acrylates Copolymer",
        "Behenyl Alcohol", "Benzyl Alcohol",
        "Acrylamide/Sodium Acryloyldimethyltaurate Copolymer", "Dimethiconol",
        "Sodium PEG-7 Olive Oil Carboxylate", "Peucedanum Graveolens Extract",
        "PEG-100 Stearate", "Stearic Acid", "Disodium EDTA", "Cetearyl Glucoside",
        "Cetearyl Alcohol", "Citric Acid", "C12-13 Pareth-3", "Laureth-7",
        "C13-14 Isoparaffin", "Sodium Hydroxide", "Caprylic/Capric Triglyceride",
        "Ethylparaben", "Methylparaben", "Propylparaben", "Fragrance",
        "Titanium Dioxide", "Mica",
    ]),
    ("The Ordinary", "Retinol 0.5% in Squalane", [
        "Squalane", "Caprylic/Capric Triglyceride",
        "Simmondsia Chinensis (Jojoba) Seed Oil", "Retinol 0.5%",
        "Solanum Lycopersicum (Tomato) Fruit Extract",
        "Rosmarinus Officinalis (Rosemary) Leaf Extract",
        "Hydroxymethoxyphenyl Decanone", "BHT",
    ]),
    ("The Ordinary", "AHA 30% + BHA 2% Peeling Solution", [
        "Glycolic Acid", "Aqua", "Aloe Barbadensis Leaf Water", "Sodium Hydroxide",
        "Daucus Carota Sativa Extract", "Propanediol", "Cocamidopropyl Dimethylamine",
        "Salicylic Acid", "Lactic Acid", "Tartaric Acid", "Citric Acid", "Panthenol",
        "Sodium Hyaluronate Crosspolymer", "Tasmannia Lanceolata Fruit/Leaf Extract",
        "Glycerin", "Pentylene Glycol", "Xanthan Gum", "Polysorbate 20",
        "Trisodium Ethylenediamine Disuccinate", "Potassium Sorbate", "Sodium Benzoate",
        "Ethylhexylglycerin", "1,2-Hexanediol", "Caprylyl Glycol",
    ]),
    ("The Ordinary", "Natural Moisturizing Factors + HA", [
        "Aqua", "Caprylic/Capric Triglyceride", "Cetyl Alcohol", "Propanediol",
        "Stearyl Alcohol", "Glycerin", "Sodium Hyaluronate", "Arginine",
        "Aspartic Acid", "Glycine", "Alanine", "Serine", "Valine", "Isoleucine",
        "Proline", "Threonine", "Histidine", "Phenylalanine", "Glucose", "Maltose",
        "Fructose", "Trehalose", "Sodium PCA", "PCA", "Sodium Lactate", "Urea",
        "Allantoin", "Linoleic Acid", "Oleic Acid", "Phytosteryl Canola Glycerides",
        "Palmitic Acid", "Stearic Acid", "Lecithin", "Triolein", "Tocopherol",
        "Carbomer", "Isoceteth-20", "Polysorbate 60", "Sodium Chloride",
        "Citric Acid", "Trisodium Ethylenediamine Disuccinate", "Pentylene Glycol",
        "Triethanolamine", "Sodium Hydroxide", "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("Aveeno", "Daily Moisturizing Lotion SPF 15", [
        "Octisalate", "Oxybenzone", "Avobenzone", "Octocrylene",
        "Avena Sativa (Oat) Kernel Flour", "Benzalkonium Chloride",
        "C12-15 Alkyl Benzoate", "Cetyl Alcohol", "Diethylhexyl 2,6-Naphthalate",
        "Dimethicone", "Disodium EDTA", "Distearyldimonium Chloride", "Glycerin",
        "Methylparaben", "Steareth-21", "Water",
    ]),
    ("Eucerin", "Advanced Repair Lotion", [
        "Water", "Glycerin", "Urea", "Cetearyl Alcohol", "Glyceryl Glucoside",
        "Cyclomethicone", "Sodium Lactate", "Butyrospermum Parkii Butter",
        "Caprylic/Capric Triglyceride", "Methylpropanediol", "Octyldodecanol",
        "Dicaprylyl Ether", "Tapioca Starch", "Glyceryl Stearate SE",
        "Hydrogenated Coco-Glycerides", "Arginine HCl", "Sodium PCA", "Dimethiconol",
        "Lactic Acid", "Chondrus Crispus", "Carnitine", "Ceramide NP", "Mannitol",
        "Serine", "Sucrose", "Citrulline", "Glycogen", "Histidine HCl", "Alanine",
        "Threonine", "Glutamic Acid", "Sodium Cetearyl Sulfate", "1,2-Hexanediol",
        "Phenoxyethanol",
    ]),
    ("Bioderma", "Sensibio H2O Micellar Water", [
        "Aqua/Water/Eau", "PEG-6 Caprylic/Capric Glycerides",
        "Fructooligosaccharides", "Mannitol", "Xylitol", "Rhamnose",
        "Cucumis Sativus (Cucumber) Fruit Extract", "Propylene Glycol",
        "Cetrimonium Bromide", "Disodium EDTA",
    ]),
    ("Vichy", "Mineral 89", [
        "Aqua/Water", "PEG/PPG/Polybutylene Glycol-8/5/3 Glycerin", "Glycerin",
        "Butylene Glycol", "Methyl Gluceth-20", "Carbomer", "Sodium Hyaluronate",
        "Phenoxyethanol", "Caprylyl Glycol", "Citric Acid", "Biosaccharide Gum-1",
    ]),
    ("Glossier", "Milky Jelly Cleanser", [
        "Water/Aqua/Eau", "Rosa Damascena Flower Water", "Glycerin", "Propanediol",
        "Isohexadecane", "Acrylamide/Sodium Acryloyldimethyltaurate Copolymer",
        "Sodium Hyaluronate", "Panthenol", "Allantoin",
        "Symphytum Officinale Root Extract", "Xylitylglucoside", "Betaine",
        "Anhydroxylitol", "Xylitol", "Ammonium Polyacryloyldimethyl Taurate",
        "Ethylhexylglycerin", "Polysorbate 80", "Sorbitan Oleate", "Benzoic Acid",
        "Citric Acid", "Sodium Hydroxide", "Potassium Sorbate", "Sodium Benzoate",
        "Geraniol", "Citronellol",
    ]),
    ("Drunk Elephant", "Protini Polypeptide Cream", [
        "Water/Aqua/Eau", "Dicaprylyl Carbonate", "Glycerin", "Cetearyl Alcohol",
        "Cetearyl Olivate", "Sorbitan Olivate", "Sclerocarya Birrea Seed Oil",
        "Bacillus/Soybean/Folic Acid Ferment Extract", "Nymphaea Alba Root Extract",
        "SH-Oligopeptide-1", "SH-Oligopeptide-2", "SH-Polypeptide-1",
        "SH-Polypeptide-9", "SH-Polypeptide-11", "Copper Palmitoyl Heptapeptide-14",
        "Heptapeptide-15 Palmitate", "Palmitoyl Tetrapeptide-7",
        "Palmitoyl Tripeptide-1", "Alanine", "Arginine", "Glycine", "Histidine",
        "Isoleucine", "Phenylalanine", "Proline", "Serine", "Threonine", "Valine",
        "Acetyl Glutamine", "Coconut Alkanes", "Coco-Caprylate/Caprate",
        "Sodium Hyaluronate", "Aspartic Acid", "Linoleic Acid", "Linolenic Acid",
        "Lecithin", "Butylene Glycol", "Polyvinyl Alcohol", "Sodium Lactate",
        "Sodium PCA", "PCA", "Sorbitan Isostearate", "Carbomer", "Polysorbate 20",
        "Polysorbate 60", "Lactic Acid/Glycolic Acid Copolymer",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer", "Xanthan Gum",
        "Isomalt", "1,2-Hexanediol", "Caprylyl Glycol", "Chlorphenesin",
        "Phenoxyethanol", "Tocopherol", "Sodium Benzoate", "Phenylpropanol",
        "Glyceryl Caprylate", "Symphytum Officinale Callus Culture Extract",
    ]),
    ("Sunday Riley", "Good Genes All-In-One Lactic Acid Treatment", [
        "Water/Eau/Aqua", "Opuntia Tuna Fruit (Prickly Pear) Extract",
        "Agave Tequilana Leaf (Blue Agave) Extract",
        "Cypripedium Pubescens (Lady's Slipper Orchid) Extract",
        "Opuntia Vulgaris (Cactus) Extract", "Aloe Barbadensis Leaf Extract",
        "Saccharomyces Cerevisiae (Yeast) Extract", "Lactic Acid",
        "Caprylic/Capric Triglyceride", "Butylene Glycol", "Squalane", "Cyclomethicone",
        "Dimethicone", "PPG-12/SMDI Copolymer", "Stearic Acid", "Cetearyl Alcohol",
        "Ceteareth-20", "Glyceryl Stearate", "PEG-100 Stearate",
        "Arnica Montana (Flower) Extract", "PEG-75 Meadowfoam Oil",
        "Glycyrrhiza Glabra (Licorice) Root Extract",
        "Cymbopogon Schoenanthus (Lemongrass) Oil", "Triethanolamine", "Xanthan Gum",
        "Phenoxyethanol", "Steareth-20", "DMDM Hydantoin",
    ]),
    ("Tatcha", "The Dewy Skin Cream", [
        "Aqua/Water/Eau",
        "Saccharomyces/Camellia Sinensis Leaf/Cladosiphon Okamuranus/Rice Ferment Filtrate",
        "Glycerin", "Propanediol", "Dimethicone", "Squalane", "Diisostearyl Malate",
        "Behenyl Alcohol", "Myristyl Myristate",
        "Dipentaerythrityl Hexahydroxystearate", "Bis-Diglyceryl Polyacyladipate-2",
        "Tridecyl Trimellitate", "Chondrus Crispus Extract",
        "Betaphycus Gelatinum Extract", "Eisenia Arborea Extract",
        "Oryza Sativa (Rice) Bran Extract", "Panax Ginseng Root Extract",
        "Origanum Majorana Leaf Extract", "Thymus Serpyllum Extract",
        "Malva Sylvestris (Mallow) Flower Extract", "Sodium Hyaluronate", "Inositol",
        "Gold", "Sericin", "Phytosteryl Macadamiate", "Butylene Glycol", "Beheneth-20",
        "Sorbitan Tristearate", "Disodium EDTA",
        "Dimethicone/Vinyl Dimethicone Crosspolymer",
        "Sodium Acrylate/Acryloyldimethyltaurate/Dimethylacrylamide Crosspolymer",
        "Caprylyl/Capryl Glucoside", "Sorbitan Isostearate", "Ethylhexylglycerin",
        "Parfum/Fragrance", "Alcohol", "Phenoxyethanol", "Mica (CI 77019)",
        "Titanium Dioxide (CI 77891)", "Tin Oxide (CI 77861)", "Violet 2 (CI 60725)",
    ]),
    ("Kiehl's", "Ultra Facial Cream", [
        "Aqua/Water", "Glycerin", "Dimethicone", "Squalane",
        "Bis-PEG-18 Methyl Ether Dimethyl Silane", "Sucrose Stearate", "Stearyl Alcohol",
        "PEG-8 Stearate", "Myristyl Myristate", "Prunus Armeniaca Kernel Oil",
        "Phenoxyethanol", "Persea Gratissima Oil", "Glyceryl Stearate", "Cetyl Alcohol",
        "Oryza Sativa Bran Oil", "Olea Europaea Fruit Oil", "Chlorphenesin",
        "Stearic Acid", "Palmitic Acid", "Carbomer",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Trisodium Ethylenediamine Disuccinate", "Prunus Amygdalus Dulcis Oil",
        "Xanthan Gum", "Ethylhexylglycerin", "Sodium Hydroxide", "Tocopherol",
        "Glycine Soja Oil", "Pseudoalteromonas Ferment Extract", "Myristic Acid",
        "Hydroxypalmitoyl Sphinganine", "Salicylic Acid", "Helianthus Annuus Seed Oil",
        "Rosmarinus Officinalis Leaf Extract", "Citric Acid",
    ]),
]


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------
WATER_VARIANTS = {
    "aqua", "water", "eau", "purified water", "aqua/water", "water/aqua",
    "aqua/water/eau", "water/aqua/eau", "water/eau/aqua", "eau/aqua/water",
    "aqua/eau", "eau/aqua", "water (aqua)", "aqua (water)",
}


def canonical(raw: str) -> tuple[str, str]:
    """Return (key, display) for counting and display purposes."""
    name = raw.strip()
    # Strip trailing percentages: "Retinol 0.5%" -> "Retinol"
    name = re.sub(r"\s+\d+(\.\d+)?%\s*$", "", name)
    # Strip trailing parenthetical annotations: "Water (Aqua)" -> "Water"
    # (but keep multilingual slash forms intact for water detection below)
    has_slash = "/" in name
    if not has_slash:
        name = re.sub(r"\s+\([^)]*\)\s*$", "", name).strip()

    key = name.lower().strip()

    # Water normalization — any variant containing water/aqua/eau tokens
    if key in WATER_VARIANTS:
        return ("aqua", "Aqua")
    # Handle "Aqua/Water (La Roche-Posay Prebiotic Thermal Water)"
    stripped = re.sub(r"\s+\([^)]*\)\s*$", "", key).strip()
    if stripped in WATER_VARIANTS:
        return ("aqua", "Aqua")

    # Titanium dioxide (various forms)
    if "titanium dioxide" in key:
        return ("titanium dioxide", "Titanium Dioxide")
    # Mica
    if key == "mica" or key.startswith("mica ("):
        return ("mica", "Mica")
    # Tin oxide
    if "tin oxide" in key:
        return ("tin oxide", "Tin Oxide")

    # Strip trailing "(CI NNNNN)" for remaining colorants
    key_clean = re.sub(r"\s*\(ci \d+\)\s*$", "", key).strip()
    if key_clean != key:
        display = re.sub(r"\s*\(CI \d+\)\s*$", "", name, flags=re.IGNORECASE).strip()
        return (key_clean, display)

    # EDTA casing
    display = name
    if "edta" in key:
        display = re.sub(r"\bEdta\b", "EDTA", display)
        display = re.sub(r"\bedta\b", "EDTA", display)

    return (key, display)


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
def classify(key: str) -> str:
    if key == "aqua":
        return "solvent"
    if key in {"alcohol", "alcohol denat.", "ethanol"}:
        return "solvent_alcohol"
    if key in {
        "glycerin", "butylene glycol", "propylene glycol", "propanediol",
        "pentylene glycol", "methylpropanediol", "1,2-hexanediol",
        "hexylene glycol", "dipropylene glycol", "ethoxydiglycol",
    }:
        return "humectant_solvent"
    if key == "niacinamide":
        return "vitamin_b3"
    if "hyaluronate" in key or key == "hyaluronic acid":
        return "humectant_ha"
    if "ceramide" in key:
        return "skin_lipid_ceramide"
    if key in {"cholesterol", "phytosphingosine", "sphinganine"} or "sphingosine" in key or "sphinganine" in key:
        return "skin_lipid"
    if key in {"dimethicone", "cyclomethicone", "dimethiconol", "cyclopentasiloxane"} or "dimethicone" in key or "siloxane" in key or "silane" in key:
        return "silicone"
    if "parfum" in key or "fragrance" in key:
        return "fragrance"
    if key.startswith("ci ") or "/ci " in key or key in {"blue 1", "yellow 5", "red 40", "violet 2"}:
        return "colorant"
    if "edta" in key or "ethylenediamine disuccinate" in key or key in {"trisodium ethylenediamine disuccinate"}:
        return "chelator"
    if "paraben" in key or key in {
        "phenoxyethanol", "chlorphenesin", "dmdm hydantoin", "sodium benzoate",
        "potassium sorbate", "benzoic acid", "ethylhexylglycerin", "caprylyl glycol",
        "benzyl alcohol", "chlorhexidine digluconate", "phenylpropanol",
        "glyceryl caprylate", "ethyl hexanediol", "benzalkonium chloride",
    }:
        return "preservative"
    if "tocopher" in key:
        return "vitamin_e"
    if key == "panthenol":
        return "provitamin_b5"
    if "ascorb" in key:
        return "vitamin_c"
    if key in {"retinol", "retinal"} or key.startswith("retinyl"):
        return "vitamin_a"
    if "peptide" in key or "polypeptide" in key or "oligopeptide" in key or key == "carnosine":
        return "peptide"
    if "ferment" in key:
        return "ferment"
    if key in {
        "cetyl alcohol", "stearyl alcohol", "cetearyl alcohol", "behenyl alcohol",
        "myristyl alcohol", "octyldodecanol", "isostearyl alcohol", "arachidyl alcohol",
    }:
        return "fatty_alcohol"
    if key in {
        "stearic acid", "palmitic acid", "myristic acid", "lauric acid",
        "oleic acid", "linoleic acid", "linolenic acid", "behenic acid",
    }:
        return "fatty_acid"
    if key in {
        "petrolatum", "mineral oil", "isohexadecane", "hydrogenated polyisobutene",
        "hydrogenated polydecene", "isobutane", "polyisobutene",
    }:
        return "petroleum_emollient"
    if key.endswith(" butter"):
        return "plant_butter"
    if key == "squalane":
        return "plant_lipid"
    if key.endswith(" oil") and "extract" not in key and "essential" not in key and "castor" not in key:
        return "plant_oil"
    if key.endswith(" extract") or key.endswith(" juice") or key.endswith(" water"):
        return "botanical_extract"
    if key in {
        "carbomer", "xanthan gum", "sodium polyacrylate", "polyacrylamide",
        "sclerotium gum", "acacia senegal gum", "tamarindus indica seed gum",
        "carrageenan", "biosaccharide gum-1", "hydroxyethylcellulose",
    } or "crosspolymer" in key or "copolymer" in key or "carbomer" in key:
        return "thickener_polymer"
    if key in {
        "titanium dioxide", "zinc oxide", "mica", "iron oxides", "tin oxide",
    }:
        return "mineral_pigment"
    if key in {
        "octisalate", "oxybenzone", "avobenzone", "octocrylene", "homosalate",
        "octinoxate", "ensulizole", "padimate o",
    }:
        return "uv_filter"
    if key in {
        "glycolic acid", "lactic acid", "salicylic acid", "tartaric acid",
        "mandelic acid", "azelaic acid", "malic acid",
    }:
        return "exfoliating_acid"
    if "snail secretion" in key:
        return "animal_derived"
    if key in {"allantoin", "madecassoside", "urea", "betaine", "arginine"}:
        return "skin_active"
    if "glycerides" in key or "stearate" in key or "isostearate" in key or "palmitate" in key or "oleate" in key or "caprylate" in key or "myristate" in key or "triglyceride" in key:
        return "emollient_ester"
    if "glucoside" in key or "polysorbate" in key or key.startswith("peg-") or key.startswith("ceteareth") or key.startswith("laureth") or key.startswith("steareth") or key.startswith("polyglyceryl") or key.startswith("beheneth"):
        return "nonionic_emulsifier"
    if "trimonium" in key or key in {"distearyldimonium chloride", "cetrimonium bromide", "behentrimonium methosulfate"}:
        return "cationic_conditioner"
    if key in {"citric acid", "sodium hydroxide", "triethanolamine", "potassium phosphate", "dipotassium phosphate", "potassium cetyl phosphate", "magnesium sulfate", "sodium chloride"}:
        return "ph_buffer"
    if key in {"geraniol", "citronellol", "limonene", "linalool", "eugenol", "citral", "coumarin", "farnesol"}:
        return "fragrance_allergen"
    if "amino" in key or key in {"glycine", "alanine", "proline", "serine", "valine", "threonine", "histidine", "phenylalanine", "aspartic acid", "glutamic acid", "isoleucine", "lysine", "leucine", "methionine", "tryptophan", "cysteine", "taurine", "hydroxyproline", "citrulline", "carnitine", "carnosine"}:
        return "amino_acid"
    if key in {"glucose", "fructose", "maltose", "sucrose", "trehalose", "mannitol", "xylitol", "sorbitol", "isomalt", "glycogen", "rhamnose", "fructooligosaccharides", "inositol", "anhydroxylitol", "xylitylglucoside"}:
        return "sugar_polyol"
    if "pca" in key or key == "sodium lactate":
        return "nmf_component"
    if "lecithin" in key or "phosphatid" in key:
        return "phospholipid"
    if key == "gold" or key == "sericin":
        return "specialty_active"
    return "other"


# ---------------------------------------------------------------------------
# Trivial filter — skip for initial research tranche
# ---------------------------------------------------------------------------
HIGH_SIGNAL_BOTANICALS = {
    "aloe barbadensis leaf juice", "aloe barbadensis leaf extract",
    "camellia sinensis leaf extract", "centella asiatica extract",
    "centella asiatica leaf extract",
    "glycyrrhiza glabra root extract",
    "rosmarinus officinalis leaf extract",
    "panax ginseng root extract",
    "camellia oleifera leaf extract",
}


def is_trivial(key: str, cls: str) -> bool:
    if key == "aqua":
        return True
    if cls in {"fragrance", "colorant", "fragrance_allergen"}:
        return True
    if cls == "solvent_alcohol":
        return True
    if key.startswith("ci ") or "/ci " in key:
        return True
    if cls == "botanical_extract" and key not in HIGH_SIGNAL_BOTANICALS:
        return True
    # "Parfum/Fragrance" composite
    if "parfum" in key or "fragrance" in key:
        return True
    return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    counts: Counter[str] = Counter()
    examples: dict[str, list[str]] = defaultdict(list)
    display_map: dict[str, str] = {}

    for brand, product, ingredients in PRODUCTS:
        label = f"{brand} {product}"
        seen: set[str] = set()
        for ing in ingredients:
            key, display = canonical(ing)
            if not key or key in seen:
                continue
            seen.add(key)
            counts[key] += 1
            if key not in display_map:
                display_map[key] = display
            examples[key].append(label)

    # Already-researched ingredients — auto-detected from research/ dir.
    # Slug format is lowercase INCI with spaces -> hyphens, so invert it.
    done = {
        f.stem.replace("-", " ")
        for f in RESEARCH_DIR.glob("*.json")
    }

    ranked = counts.most_common()

    # Write CSV
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "rank", "ingredient", "normalized_inci", "frequency",
            "example_products", "class_guess", "non_trivial", "research_status",
        ])
        for rank, (key, count) in enumerate(ranked, 1):
            display = display_map[key]
            normalized = display.upper()
            cls = classify(key)
            trivial = is_trivial(key, cls)
            status = "done" if key in done else "pending"
            ex = "; ".join(examples[key][:3])
            w.writerow([
                rank, display, normalized, count, ex, cls,
                "no" if trivial else "yes", status,
            ])

    # Inline summary
    print(f"CSV written: {OUT_CSV}")
    print(f"Products surveyed: {len(PRODUCTS)}")
    print(f"Unique ingredients: {len(counts)}")
    print()
    print(f"{'rnk':>3}  {'ingredient':40s}  {'freq':>4}  {'class':22s}  flags")
    print("-" * 92)
    for rank, (key, count) in enumerate(ranked[:25], 1):
        cls = classify(key)
        trivial = is_trivial(key, cls)
        flags = []
        if key in done:
            flags.append("DONE")
        if trivial:
            flags.append("trivial")
        flag_str = ",".join(flags)
        print(f"{rank:>3}  {display_map[key]:40s}  {count:>4}  {cls:22s}  {flag_str}")

    print()
    print("TOP 10 NON-TRIVIAL (kickoff candidates):")
    print("-" * 92)
    non_trivial_ranked = [
        (k, c) for k, c in ranked
        if not is_trivial(k, classify(k)) and k not in done
    ]
    for rank, (key, count) in enumerate(non_trivial_ranked[:10], 1):
        print(f"{rank:>3}  {display_map[key]:40s}  {count:>4}  {classify(key):22s}")


if __name__ == "__main__":
    main()
