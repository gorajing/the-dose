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
import json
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
    ("CeraVe", "AM Facial Moisturizing Lotion SPF 30", [
        "Homosalate", "Menthyl Anthranilate", "Octinoxate", "Octocrylene",
        "Zinc Oxide", "Water", "Aluminum Starch Octenylsuccinate",
        "Behentrimonium Methosulfate", "Cetearyl Alcohol", "Carbomer",
        "Ceramide AP", "Ceramide NP", "Ceramide EOP", "Cholesterol",
        "Dimethicone", "Disodium EDTA", "Glycerin", "Hydroxyethylcellulose",
        "Methylparaben", "Niacinamide", "Propylparaben", "Phytosphingosine",
        "Sodium Hyaluronate", "Sodium Lauroyl Lactylate", "Xanthan Gum",
    ]),
    ("La Roche-Posay", "Anthelios Melt-in Milk Sunscreen SPF 60", [
        "Homosalate", "Ethylhexyl Salicylate", "Octocrylene", "Dimethicone",
        "Styrene/Acrylates Copolymer", "Polymethylsilsesquioxane",
        "Butyloctyl Salicylate", "Glycerin", "Alcohol Denat",
        "Poly C10-30 Alkyl Acrylate", "Caprylyl Methicone", "Trisiloxane",
        "Acrylates/Dimethicone Copolymer",
        "Diethylhexyl Syringylidenemalonate", "Glyceryl Stearate",
        "PEG-100 Stearate", "Phenoxyethanol", "Potassium Cetyl Phosphate",
        "Propylene Glycol", "Caprylyl Glycol", "PEG-8 Laurate",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Triethanolamine",
        "Tocopherol", "Inulin Lauryl Carbamate", "Disodium EDTA",
        "P-Anisic Acid", "Caprylic/Capric Triglyceride", "Xanthan Gum",
        "Cassia Alata Leaf Extract", "Maltodextrin",
        "Sodium Dodecylbenzenesulfonate",
    ]),
    ("Neutrogena", "Ultra Sheer Dry-Touch Sunscreen Broad Spectrum SPF 55", [
        "Avobenzone", "Homosalate", "Octisalate", "Octocrylene", "Oxybenzone",
        "Water", "Butyloctyl Salicylate", "Styrene/Acrylates Copolymer",
        "Silica", "Diethylhexyl 2,6-Naphthalate", "VP/Hexadecene Copolymer",
        "Dimethicone", "Caprylyl Methicone", "Phenoxyethanol",
        "Ethylhexylglycerin", "Glyceryl Stearate", "PEG-100 Stearate",
        "Trimethylsiloxysilicate", "Sodium Polyacrylate", "Methylparaben",
        "Behenyl Alcohol", "Xanthan Gum", "Propylparaben", "Ethylparaben",
        "Fragrance", "Disodium EDTA", "BHT", "Iodopropynyl Butylcarbamate",
    ]),
    ("Supergoop!", "Unseen Sunscreen SPF 40", [
        "Avobenzone", "Homosalate", "Octisalate", "Octocrylene",
        "Isododecane", "Dimethicone Crosspolymer",
        "Dimethicone/Bis-Isobutyl PPG-20 Crosspolymer",
        "Polymethylsilsesquioxane", "Isohexadecane", "Dicaprylyl Carbonate",
        "Meadowfoam Estolide", "Caprylic/Capric Triglyceride", "Polyester-7",
        "Neopentyl Glycol Diheptanoate", "Lithothamnion Calcareum Extract",
        "Caprylyl Glycol", "Butyrospermum Parkii Butter", "Jojoba Esters",
        "Mannitol", "Boswellia Serrata Resin Extract", "Lecithin",
        "Microcrystalline Cellulose", "Diatomaceous Earth", "Zinc Sulfate",
        "Silica", "Tocopherol",
    ]),
    ("EltaMD", "UV Clear Broad-Spectrum SPF 46", [
        "Zinc Oxide", "Octinoxate", "Purified Water", "Cyclopentasiloxane",
        "Niacinamide", "Octyldodecyl Neopentanoate",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Polyisobutene", "PEG-7 Trimethylolpropane Coconut Ether",
        "Sodium Hyaluronate", "Tocopheryl Acetate", "Lactic Acid",
        "Oleth-3 Phosphate", "Phenoxyethanol", "Butylene Glycol",
        "Iodopropynyl Butylcarbamate", "Triethoxycaprylylsilane",
    ]),
    ("La Roche-Posay", "Anthelios Clear Skin Dry Touch Sunscreen SPF 60", [
        "Avobenzone", "Homosalate", "Octisalate", "Octocrylene", "Water",
        "Silica", "Dicaprylyl Carbonate", "Styrene/Acrylates Copolymer",
        "Butyloctyl Salicylate", "Methyl Methacrylate Crosspolymer",
        "Nylon-12", "PEG-100 Stearate", "Glyceryl Stearate", "Perlite",
        "Beeswax", "Ammonium Polyacryloyldimethyl Taurate", "Phenoxyethanol",
        "PEG-8 Laurate", "Behenyl Alcohol", "Sodium Stearoyl Glutamate",
        "Chlorphenesin", "P-Anisic Acid", "Xanthan Gum", "Tocopherol",
        "Disodium EDTA", "Arachidyl Alcohol",
        "Diethylhexyl Syringylidenemalonate", "Propylene Glycol",
        "Cassia Alata Leaf Extract", "Maltodextrin", "Stearyl Alcohol",
        "T-Butyl Alcohol", "Caprylic/Capric Triglyceride",
    ]),
    ("FENTY SKIN", "Hydra Vizor Invisible Moisturizer SPF 30", [
        "Avobenzone", "Homosalate", "Octisalate", "Water", "Glycerin",
        "Carthamus Tinctorius Oleosomes", "Pentylene Glycol",
        "Butylene Glycol", "C12-15 Alkyl Benzoate", "Niacinamide",
        "Zea Mays Starch", "Hyaluronic Acid", "Sodium Hyaluronate",
        "Citrullus Lanatus Seed Extract", "Adansonia Digitata Pulp Extract",
        "Barosma Betulina Leaf Extract", "Aloe Barbadensis Leaf Juice",
        "Tocopheryl Acetate", "Gluconolactone", "Sorbitan Oleate",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Dimethicone", "Isohexadecane", "Ethylhexyl Methoxycrylene",
        "Polysorbate 80", "Xanthan Gum", "Sodium Hydroxide", "Citric Acid",
        "Potassium Hydroxide", "Tocopherol",
        "Trisodium Ethylenediamine Disuccinate", "Ethylhexylglycerin",
        "Sodium Benzoate", "Potassium Sorbate", "Phenoxyethanol", "Fragrance",
        "Benzyl Salicylate", "Citral", "Hexyl Cinnamal", "Limonene",
        "Linalool", "CI 17200",
    ]),
    ("Purito", "Centella Green Level Unscented Sun SPF50+ PA++++", [
        "Water", "Butylene Glycol", "Butyloctyl Salicylate", "Glycerin",
        "Diethylamino Hydroxybenzoyl Hexyl Benzoate",
        "Hydrogenated Polyisobutene", "Acrylates Copolymer", "Silica",
        "1,2-Hexanediol", "Niacinamide", "Dibutyl Adipate",
        "Ethylhexyl Triazone", "Polyglyceryl-3 Methylglucose Distearate",
        "Cetearyl Olivate", "Cetearyl Alcohol", "Dicaprylyl Carbonate",
        "Sorbitan Olivate", "Glyceryl Stearate",
        "Methyl Glucose Sesquistearate", "Sorbitan Stearate",
        "Centella Asiatica Extract", "Madecassoside", "Asiaticoside",
        "Madecassic Acid", "Asiatic Acid",
        "Pentaerythrityl Tetra-Di-T-Butyl Hydroxyhydrocinnamate",
        "Disodium EDTA", "Adenosine", "Hyaluronic Acid", "Caprylyl Glycol",
        "Ethylhexylglycerin", "Tocopherol",
    ]),
    ("Beauty of Joseon", "Relief Sun Rice + Probiotics SPF 50+ PA++++", [
        "Water", "Oryza Sativa (Rice) Extract", "Dibutyl Adipate",
        "Propanediol", "Diethylamino Hydroxybenzoyl Hexyl Benzoate",
        "Polymethylsilsesquioxane", "Ethylhexyl Triazone", "Niacinamide",
        "Methylene Bis-Benzotriazolyl Tetramethylbutylphenol",
        "Coco-Caprylate/Caprate", "Caprylyl Methicone",
        "Diethylhexyl Butamido Triazone", "Glycerin", "Butylene Glycol",
        "Oryza Sativa (Rice) Germ Extract", "Camellia Sinensis Leaf Extract",
        "Lactobacillus/Pumpkin Ferment Extract",
        "Bacillus/Soybean Ferment Extract",
        "Saccharum Officinarum (Sugarcane) Extract",
        "Macrocystis Pyrifera (Kelp) Extract",
        "Cocos Nucifera (Coconut) Fruit Extract",
        "Panax Ginseng Root Extract", "Monascus/Rice Ferment",
        "Pentylene Glycol", "Behenyl Alcohol", "Poly C10-30 Alkyl Acrylate",
        "Polyglyceryl-3 Methylglucose Distearate", "Decyl Glucoside",
        "Tromethamine", "Carbomer",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "1,2-Hexanediol",
        "Sodium Stearoyl Glutamate", "Polyacrylate Crosspolymer-6",
        "Ethylhexylglycerin", "Adenosine", "Xanthan Gum", "Tocopherol",
        "Lactobacillus/Rice Ferment", "Aspergillus Ferment",
        "Saccharomyces/Rice Ferment Filtrate",
    ]),
    ("Biore", "UV Aqua Rich Watery Essence SPF 50+ PA++++", [
        "Water", "Alcohol", "Ethylhexyl Methoxycinnamate",
        "Lauryl Methacrylate/Sodium Methacrylate Crosspolymer",
        "C12-15 Alkyl Benzoate",
        "Bis-Ethylhexyloxyphenol Methoxyphenyl Triazine",
        "Diethylamino Hydroxybenzoyl Hexyl Benzoate", "Dimethicone",
        "Ethylhexyl Triazone", "Silica Dimethyl Silylate",
        "Dipropylene Glycol", "Xylitol", "Dextrin Palmitate",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Dimethicone/Vinyl Dimethicone Crosspolymer", "Polysilicone-9",
        "Glyceryl Stearate", "Aminomethyl Propanol",
        "Vinyl Dimethicone/Methicone Silsesquioxane Crosspolymer", "Agar",
        "Isoceteth-20", "C30-45 Alkyl Methicone", "Polyvinyl Alcohol",
        "C30-45 Olefin", "Sodium Hydroxide", "Butylene Glycol",
        "Propylene Glycol", "Sodium Hyaluronate", "Royal Jelly Extract",
        "Citrus Aurantium Dulcis Fruit Extract",
        "Citrus Grandis Fruit Extract", "Citrus Limon Fruit Extract",
        "Phenoxyethanol", "EDTA", "BHT", "Fragrance",
    ]),
    ("Coola", "Classic Face Organic Sunscreen Lotion SPF 30", [
        "Avobenzone", "Homosalate", "Octisalate", "Octocrylene",
        "Aloe Barbadensis Leaf Juice", "Brassica Campestris Seed Oil",
        "Butylene Glycol", "Camelina Sativa Seed Oil", "Caprylyl Glycol",
        "Carthamus Tinctorius Oleosomes", "Carthamus Tinctorius Seed Oil",
        "Carthamus Tinctorius Seedcake Extract", "Decyl Glucoside",
        "Dimethicone", "Flavor", "Glycerin", "Hydrogenated Methyl Abietate",
        "Hydrolyzed Jojoba Esters", "Jojoba Esters",
        "Limnanthes Alba Seed Oil", "Mauritia Flexuosa Fruit Oil",
        "1,2-Hexanediol", "Opuntia Ficus-Indica Flower Extract",
        "Polyacrylate Crosspolymer-6", "Rubus Idaeus Seed Oil", "Silica",
        "Sodium Phytate", "Squalane", "Tropolone", "Xanthan Gum",
    ]),
    ("Supergoop!", "Play Everyday Lotion SPF 50", [
        "Avobenzone", "Homosalate", "Octisalate", "Water", "Polyester-8",
        "Acrylates Copolymer", "Diisopropyl Sebacate", "Glycerin",
        "Isodecyl Neopentanoate", "Isododecane", "Lauryl Lactate",
        "Cetyl Alcohol", "Potassium Cetyl Phosphate",
        "Brassica Campestris/Aleurites Fordi Oil Copolymer",
        "Oryza Sativa (Rice) Bran Extract", "Cetearyl Olivate",
        "Ammonium Acryloyldimethyltaurate/VP Copolymer",
        "Hydroxyacetophenone", "Sorbitan Olivate",
        "Diethylhexyl Syringylidenemalonate",
        "Aniba Rosaeodora (Rosewood) Wood Oil", "Chlorphenesin",
        "Citrus Aurantium Dulcis (Orange) Peel Oil",
        "Citrus Limon (Lemon) Peel Oil", "Ethylhexylglycerin",
        "Eucalyptus Globulus Leaf Oil",
        "Ocimum Basilicum (Basil) Flower/Leaf Extract",
        "Pelargonium Graveolens Flower Oil", "Pogostemon Cablin Oil",
        "Pentylene Glycol", "1,2-Hexanediol", "Caprylyl Glycol",
        "Xanthan Gum", "Helianthus Annuus (Sunflower) Extract",
        "Behenic Acid", "Cetyl Behenate", "Isostearyl Isostearate",
        "Trisodium Ethylenediamine Disuccinate", "Tocopherol", "Allantoin",
        "Rosmarinus Officinalis (Rosemary) Leaf Extract",
        "Caprylic/Capric Triglyceride", "Panthenol",
        "Pentasodium Triphosphate", "Citric Acid",
    ]),
    ("Drunk Elephant", "Umbra Tinte Physical Daily Defense SPF 30", [
        "Water", "Zinc Oxide", "Caprylic/Capric Triglyceride",
        "Dicaprylyl Carbonate", "Glycerin", "Pentylene Glycol", "Steareth-2",
        "Propanediol", "Steareth-21", "Polyhydroxystearic Acid",
        "Cetearyl Alcohol", "Silica", "Sclerocarya Birrea Seed Oil",
        "Triethoxycaprylylsilane", "Caprylyl Glycol", "Cetearyl Glucoside",
        "Sodium Stearoyl Glutamate", "Xanthan Gum", "CI 77492",
        "Aloe Barbadensis Leaf Extract", "Tocopheryl Acetate",
        "Trisodium Ethylenediamine Disuccinate", "CI 77491",
        "Caprylhydroxamic Acid", "Haematococcus Pluvialis Extract",
        "Raspberry Seed Oil/Tocopheryl Succinate Aminopropanediol Esters",
        "Tetrahexyldecyl Ascorbate", "Tocopherol", "Phenoxyethanol",
        "Chondrus Crispus Extract", "Sodium C14-16 Olefin Sulfonate",
        "CI 77499", "Glycine", "Sucrose", "Acetyl Glucosamine",
        "Helianthus Annuus (Sunflower) Sprout Extract",
        "Hydrolyzed Wheat Protein", "Simmondsia Chinensis (Jojoba) Seed Oil",
        "Helianthus Annuus (Sunflower) Seed Oil", "Lecithin", "Sea Water",
        "Chlorphenesin", "Sodium Dehydroacetate",
        "Vitis Vinifera (Grape) Juice Extract",
    ]),
    ("SkinCeuticals", "C E Ferulic", [
        "Water", "Ethoxydiglycol", "L-Ascorbic Acid", "Propylene Glycol",
        "Glycerin", "Laureth-23", "Alpha Tocopherol", "Phenoxyethanol",
        "Triethanolamine", "Ferulic Acid", "Panthenol", "Sodium Hyaluronate",
    ]),
    ("Drunk Elephant", "C-Firma Day Serum", [
        "Water", "Dimethyl Isosorbide", "Ascorbic Acid", "Laureth-23",
        "Glycerin", "Lactobacillus/Pumpkin Ferment Extract",
        "Sclerocarya Birrea Seed Oil", "Dipotassium Glycyrrhizate",
        "Glycyrrhiza Glabra (Licorice) Root Extract",
        "Vitis Vinifera (Grape) Juice Extract",
        "Phyllanthus Emblica Fruit Extract", "Camellia Sinensis Leaf Extract",
        "Tocopherol", "Lactobacillus/Punica Granatum Fruit Ferment Extract",
        "Sodium Hyaluronate Crosspolymer", "Hydrolyzed Quinoa",
        "Phytosterols", "Glutamylamidoethyl Imidazole",
        "Hydrolyzed Wheat Protein", "Ferulic Acid", "Acetyl Glucosamine",
        "Sodium Hyaluronate", "Tetrahydrobisdemethoxydiferuloylmethane",
        "Tetrahydrodemethoxydiferuloylmethane", "Tetrahydrodiferuloylmethane",
        "Glycine", "Leuconostoc/Radish Root Ferment Filtrate", "Sucrose",
        "Maltodextrin", "Chondrus Crispus Extract",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Isohexadecane", "Phenoxyethanol", "Caprylhydroxamic Acid",
        "Caprylyl Glycol", "Sorbitan Isostearate", "Propanediol",
        "Pentylene Glycol", "Xanthan Gum", "Butylene Glycol",
        "Sodium Hydroxide", "Chlorphenesin", "Polysorbate 60",
        "Sodium Dehydroacetate", "Potassium Sorbate", "Sorbic Acid",
        "Ethylhexylglycerin",
    ]),
    ("Paula's Choice", "C15 Super Booster", [
        "Aqua", "Ascorbic Acid", "Butylene Glycol", "Ethoxydiglycol",
        "Glycerin", "PPG-26-Buteth-26", "PEG-40 Hydrogenated Castor Oil",
        "Pentylene Glycol", "Tocopherol", "Sodium Hyaluronate",
        "Hexanoyl Dipeptide-3 Norleucine Acetate", "Lecithin", "Ferulic Acid",
        "Panthenol", "Bisabolol", "Oryza Sativa Bran Extract",
        "Hordeum Vulgare Extract", "Propyl Gallate", "Sodium Gluconate",
        "Sodium Hydroxide", "Phenoxyethanol", "Ethylhexylglycerin",
    ]),
    ("The Ordinary", "Vitamin C Suspension 23% + HA Spheres 2%", [
        "Ascorbic Acid", "Squalane", "Isodecyl Neopentanoate",
        "Isononyl Isononanoate", "Coconut Alkanes",
        "Ethylene/Propylene/Styrene Copolymer", "Ethylhexyl Palmitate",
        "Silica Dimethyl Silylate", "Sodium Hyaluronate", "Glucomannan",
        "Coco-Caprylate/Caprate", "Butylene/Ethylene/Styrene Copolymer",
        "Acrylates/Ethylhexyl Acrylate Crosspolymer", "Trihydroxystearin",
        "BHT",
    ]),
    ("La Roche-Posay", "Pure Vitamin C10 Serum", [
        "Aqua", "Ascorbic Acid", "Cyclohexasiloxane", "Glycerin",
        "Alcohol Denat", "Potassium Hydroxide", "Polymethylsilsesquioxane",
        "Polysilicone-11", "Dimethicone", "Propylene Glycol",
        "Pentaerythrityl Tetraethylhexanoate", "C13-14 Isoparaffin",
        "PEG-20 Methyl Glucose Sesquistearate", "Sodium Hyaluronate",
        "Adenosine", "Poloxamer 338", "Ammonium Polyacryloyldimethyl Taurate",
        "Disodium EDTA", "Hydrolyzed Hyaluronic Acid", "Caprylyl Glycol",
        "Laureth-7", "Acetyl Dipeptide-1 Cetyl Ester", "Xanthan Gum",
        "Toluene Sulfonic Acid", "Polyacrylamide", "Tocopherol",
        "Salicylic Acid", "Parfum",
    ]),
    ("Mad Hippie", "Vitamin C Serum", [
        "Water", "Sodium Ascorbyl Phosphate", "C12-15 Alkyl Benzoate",
        "Glycerin", "Sodium Levulinate", "Sodium Anisate",
        "Salvia Sclarea Oil", "Citrus Grandis Extract", "Hyaluronic Acid",
        "Amorphophallus Konjac Root Powder", "Aloe Barbadensis Leaf",
        "Tocopherol", "Ferulic Acid", "Chamomilla Recutita Flower Extract",
        "Sodium Phytate", "Xanthan Gum", "Hydroxyethylcellulose",
    ]),
    ("Maelove", "Glow Maker", [
        "Water", "Ascorbic Acid", "Ethoxydiglycol",
        "Aloe Barbadensis Leaf Juice", "Vitis Vinifera (Grape) Seed Extract",
        "Glycerin", "Sodium Hyaluronate", "Magnolia Officinalis Bark Extract",
        "Tocopherol", "Xanthan Gum", "Ferulic Acid", "Lecithin",
        "Disodium EDTA", "Sodium Metabisulfite",
        "Citrus Aurantium Dulcis (Orange) Callus Culture Extract",
        "Ethylhexylglycerin", "Maltodextrin", "Triethanolamine",
        "Phenoxyethanol",
    ]),
    ("Paula's Choice", "Clinical 1% Retinol Treatment", [
        "Aqua", "Dimethicone", "Glycerin", "Butylene Glycol",
        "Isononyl Isononanoate", "Castor Isostearate Succinate",
        "Glyceryl Stearate", "C12-15 Alkyl Benzoate",
        "Dimethicone Crosspolymer", "PEG-33", "Polysorbate 20",
        "Behenyl Alcohol", "Retinol", "Tetrahexyldecyl Ascorbate",
        "Ceramide 2", "Palmitoyl Oligopeptide", "Palmitoyl Tetrapeptide-7",
        "Sodium Hyaluronate", "Dipotassium Glycyrrhizate",
        "Glycyrrhiza Glabra Root Extract", "Avena Sativa Kernel Extract",
        "Arctium Lappa Root Extract", "Salix Alba Bark Extract",
        "Glycine Soja Sterols", "Lecithin", "Allantoin", "Tocopheryl Acetate",
        "Hydrolyzed Soy Protein", "Sorbitan Laurate",
        "Acetyl Dipeptide-1 Cetyl Ester", "Disodium EDTA",
        "Hydroxyethylcellulose", "Sodium Hydroxide", "Tribehenin",
        "Caprylyl Glycol", "Ethylhexylglycerin", "Pentylene Glycol",
        "PEG-100 Stearate", "PEG-75 Shea Butter Glycerides",
        "PPG-12/SMDI Copolymer", "PEG-10 Phytosterol", "PEG-8 Dimethicone",
        "PEG-14", "Pentaerythrityl Tetraisostearate",
        "Polymethylsilsesquioxane", "Magnesium Aluminum Silicate",
        "Arachidyl Glucoside", "Sclerotium Gum", "Arachidyl Alcohol",
        "Benzoic Acid", "Sodium Carbomer", "Phenoxyethanol",
    ]),
    ("The Ordinary", "Granactive Retinoid 2% Emulsion", [
        "Aqua", "Glycerin", "Ethyl Linoleate", "Propanediol",
        "Caprylic/Capric Triglyceride", "Cetearyl Isononanoate", "Bisabolol",
        "Hydroxypinacolone Retinoate", "Retinol",
        "Tasmannia Lanceolata Fruit/Leaf Extract", "Dimethyl Isosorbide",
        "Inulin Lauryl Carbamate", "Glyceryl Stearate", "Ceteareth-12",
        "Ceteareth-20", "Cetearyl Alcohol", "Carrageenan", "Xanthan Gum",
        "Acacia Senegal Gum", "Cetyl Palmitate", "Sucrose Laurate",
        "Polysorbate 20", "Behentrimonium Chloride", "Potassium Citrate",
        "Trisodium Ethylenediamine Disuccinate", "Disodium EDTA",
        "Dehydroacetic Acid", "Benzoic Acid", "Ethylhexylglycerin",
        "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("Olay", "Regenerist Retinol 24 Night Moisturizer", [
        "Water", "Dimethicone", "Glycerin", "Tapioca Starch",
        "Dimethicone Crosspolymer", "Retinol", "Retinyl Propionate",
        "Niacinamide", "Palmitoyl Pentapeptide-4", "C13-14 Isoparaffin",
        "Dimethiconol", "Polysorbate 20", "Laureth-4", "Laureth-7",
        "Disodium EDTA", "Polyacrylamide",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Aminomethyl Propanol", "Polymethylsilsesquioxane",
        "Titanium Dioxide", "DMDM Hydantoin", "Iodopropynyl Butylcarbamate",
    ]),
    ("Neutrogena", "Rapid Wrinkle Repair Retinol Regenerating Cream", [
        "Water", "Pentaerythrityl Tetraethylhexanoate", "Glycerin",
        "Dimethicone", "PPG-15 Stearyl Ether", "Stearyl Alcohol",
        "Cetearyl Alcohol", "Butylene Glycol", "Glyceryl Behenate",
        "Ceteareth-20", "Isohexadecane", "Dimethicone Crosspolymer",
        "Cyclopentasiloxane", "Cellulose", "Sodium Polyacrylate",
        "Phenoxyethanol", "Caprylyl Glycol",
        "Sodium Acryloyldimethyltaurate/VP Crosspolymer", "Polyacrylamide",
        "Fragrance", "C13-14 Isoparaffin", "Chlorphenesin", "Polysorbate 20",
        "Hydrolyzed Myrtus Communis Leaf Extract", "Retinol", "BHT",
        "Sodium Hyaluronate", "Disodium EDTA", "Sodium Hydroxide",
        "Laureth-7", "Ascorbic Acid",
    ]),
    ("RoC", "Retinol Correxion Deep Wrinkle Night Cream", [
        "Water", "Dimethicone", "Glycerin", "Ethylhexyl Hydroxystearate",
        "Isodecyl Neopentanoate", "Tetrahydroxypropyl Ethylenediamine",
        "Stearyl Alcohol", "Cetearyl Alcohol", "Glyceryl Stearate",
        "PEG-100 Stearate", "Ceteareth-20", "Steareth-10", "Phenoxyethanol",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Methyl Methacrylate Crosspolymer", "Caprylyl Glycol",
        "Aluminum Starch Octenylsuccinate", "Squalane", "Glycolic Acid",
        "Fragrance", "Butyrospermum Parkii Butter", "Methylparaben",
        "Citric Acid", "Xanthan Gum", "Propylparaben", "Retinol",
        "Polysorbate 20", "BHT", "Disodium EDTA", "Polysorbate 60",
        "Ascorbic Acid", "Magnesium Aspartate", "Zinc Gluconate",
        "Copper Gluconate",
    ]),
    ("Medik8", "Crystal Retinal 3", [
        "Water", "Caprylic/Capric Triglyceride", "Glycerin", "Isododecane",
        "Cetearyl Olivate",
        "Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Cetearyl Alcohol", "PPG-12/SMDI Copolymer", "Sorbitan Olivate",
        "Tocopheryl Acetate", "Cyclodextrin", "Squalane",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Hydroxyacetophenone", "3-O-Ethyl Ascorbic Acid",
        "Hydroxypropyl Methylcellulose", "Sodium Hyaluronate",
        "Phenoxyethanol", "Tetrahexyldecyl Ascorbate",
        "Daucus Carota Sativa Seed Oil", "Retinal",
        "Rubus Chamaemorus Seed Oil", "Alumina", "Isostearic Acid",
        "Lecithin", "Polyglyceryl-3 Polyricinoleate",
        "Lonicera Japonica Flower Extract",
        "Lonicera Caprifolium Flower Extract", "Polyhydroxystearic Acid",
        "Stearic Acid", "Sodium Polyaspartate", "Pentylene Glycol",
        "Citric Acid", "Polysorbate 60", "Disodium EDTA",
        "Ethylhexylglycerin", "BHT", "Sorbitan Isostearate",
        "Vanilla Planifolia Fruit Extract", "Dipteryx Odorata Bean Extract",
        "Coumarin", "Red 4", "Titanium Dioxide",
    ]),
    ("Sunday Riley", "A+ High Dose Retinoid Serum", [
        "Water", "Propanediol", "Dimethyl Isosorbide", "Triheptanoin",
        "Dimethicone", "Glycerin", "Pentylene Glycol", "Hexyldecanol",
        "Disiloxane", "Cetyl PEG/PPG-10/1 Dimethicone", "Diheptyl Succinate",
        "Propylene Carbonate", "Hydroxypinacolone Retinoate",
        "PPG-24-Glycereth-24", "Phenyl Trimethicone", "Retinol", "Ubiquinone",
        "Honey Extract", "Sodium Hyaluronate Crosspolymer", "Algae Extract",
        "Zingiber Officinale Extract", "Opuntia Ficus-Indica Fruit Extract",
        "Bisabolol", "Butyrospermum Parkii Butter", "Phospholipids",
        "Saccharomyces Cerevisiae Extract", "Lecithin",
        "Sodium Acrylates Copolymer", "Hydrogenated Polyisobutene",
        "1,2-Hexanediol", "4-T-Butylcyclohexanol", "Polyglyceryl-10 Stearate",
        "Caprylyl Glycol", "Helianthus Annuus Seed Oil", "Sorbitol",
        "Cetylhydroxyproline Palmitamide", "Polysilicone-11", "Benzoic Acid",
        "Dehydroacetic Acid", "Sodium Phytate", "Glyceryl Polyacrylate",
        "Polysorbate", "Hydroxyphenyl Propamidobenzoic Acid", "Stearic Acid",
        "Brassica Campestris Sterols", "PVP",
        "Capryloyl Glycerin/Sebacic Acid Copolymer", "Sodium Benzoate",
        "Alcohol", "Potassium Phosphate", "Decyl Glucoside", "Phenoxyethanol",
        "Hexylene Glycol", "Potassium Sorbate", "Tocopherol",
    ]),
    ("Shani Darden", "Retinol Reform", [
        "Aqua", "Caprylic/Capric Triglyceride", "Glycerin",
        "Pyrus Malus Fruit Extract", "Lactic Acid",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Lactobacillus Ferment", "Isohexadecane", "Retinol",
        "Copernicia Cerifera Cera", "Glucosamine HCl", "Plankton Extract",
        "Camellia Sinensis Leaf Extract", "Aloe Barbadensis Leaf Juice",
        "Tocopheryl Acetate", "Hydrogenated Lecithin", "Linoleic Acid",
        "Glycine Soja Sterols", "Phospholipids", "Propanediol",
        "Sodium Cocoamphoacetate", "Polysorbate 60",
        "Oryza Sativa Bran Extract", "Rosmarinus Officinalis Leaf Extract",
        "Helianthus Annuus Extract", "Tocopherol",
        "Cyamopsis Tetragonoloba Gum", "Maltodextrin", "Xanthan Gum",
        "Lecithin", "Hydrolyzed Algin", "Xylitylglucoside", "Anhydroxylitol",
        "Xylitol", "Tetrasodium Glutamate Diacetate", "BHT", "BHA",
        "Sodium Hydroxide", "Phenoxyethanol", "Caprylyl Glycol",
        "Ethylhexylglycerin", "Hexylene Glycol",
    ]),
    ("COSRX", "AHA/BHA Clarifying Treatment Toner", [
        "Mineral Water", "Salix Alba (Willow) Bark Water",
        "Pyrus Malus (Apple) Fruit Water", "Butylene Glycol",
        "1,2-Hexanediol", "Sodium Lactate", "Glycolic Acid", "Water",
        "Betaine Salicylate", "Allantoin", "Panthenol", "Ethyl Hexanediol",
    ]),
    ("Klairs", "Supple Preparation Facial Toner", [
        "Aqua", "Butylene Glycol", "Dimethyl Sulfone", "Betaine",
        "Caprylic/Capric Triglyceride", "Disodium EDTA",
        "Glycyrrhiza Glabra Root Extract", "Centella Asiatica Extract",
        "Chlorphenesin", "Tocopheryl Acetate", "Glycerin", "Arginine",
        "Carbomer", "Panthenol", "Luffa Cylindrica Fruit/Leaf/Stem Extract",
        "1,2-Hexanediol", "Hydroxyethylcellulose",
        "Aloe Barbadensis Leaf Extract", "Althaea Rosea Flower Extract",
        "Portulaca Oleracea Extract", "Polyquaternium-51", "Beta-Glucan",
        "Lysine HCl", "Sodium Ascorbyl Phosphate", "Sodium Hyaluronate",
        "Acetyl Methionine", "Theanine", "Proline", "Natto Gum",
        "Disodium Phosphate", "Polysorbate 60", "Sodium Phosphate",
        "Citrus Limon Peel Oil", "Lavandula Angustifolia Oil",
        "Citrus Aurantium Dulcis Peel Oil",
        "Pelargonium Graveolens Flower Oil", "Cananga Odorata Flower Oil",
        "Eucalyptus Globulus Leaf Oil", "Copper Tripeptide-1",
    ]),
    ("Klairs", "Freshly Juiced Vitamin C Serum", [
        "Water", "Propylene Glycol", "Ascorbic Acid", "Hydroxyethylcellulose",
        "Centella Asiatica Extract", "Citrus Junos Fruit Extract",
        "Illicium Verum (Anise) Fruit Extract",
        "Citrus Paradisi (Grapefruit) Fruit Extract",
        "Nelumbium Speciosum Flower Extract",
        "Paeonia Suffruticosa Root Extract",
        "Scutellaria Baicalensis Root Extract", "Polysorbate 60",
        "Brassica Oleracea Italica (Broccoli) Extract",
        "Chaenomeles Sinensis Fruit Extract", "Orange Oil",
        "Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Disodium EDTA", "Lavandula Angustifolia (Lavender) Oil",
        "Camellia Sinensis Callus Culture Extract",
        "Larix Europaea Wood Extract", "Chrysanthellum Indicum Extract",
        "Rheum Palmatum Root Extract", "Asarum Sieboldi Root Extract",
        "Quercus Mongolia Leaf Extract", "Persicaria Hydropiper Extract",
        "Corydalis Turtschaninovii Root Extract",
        "Coptis Chinensis Root Extract", "Magnolia Obovata Bark Extract",
        "Lysine HCl", "Proline", "Sodium Ascorbyl Phosphate",
        "Acetyl Methionine", "Theanine", "Lecithin", "Acetyl Glutamine",
        "sh-Oligopeptide-1", "sh-Oligopeptide-2", "sh-Polypeptide-1",
        "sh-Polypeptide-9", "sh-Polypeptide-11",
        "Bacillus/Soybean/Folic Acid Ferment Extract", "Sodium Hyaluronate",
        "Caprylyl Glycol", "Butylene Glycol", "1,2-Hexanediol",
    ]),
    ("Laneige", "Water Sleeping Mask", [
        "Water", "Butylene Glycol", "Cyclopentasiloxane", "Glycerin",
        "Cyclohexasiloxane", "Trehalose", "Sodium Hyaluronate",
        "Oenothera Biennis Root Extract", "Prunus Armeniaca Fruit Extract",
        "Beta-Glucan", "Chenopodium Quinoa Seed Extract",
        "Ascorbyl Glucoside", "Magnesium Sulfate", "Zinc Sulfate",
        "Manganese Sulfate", "Calcium Chloride", "Potassium Alginate",
        "Ammonium Acryloyldimethyltaurate/VP Copolymer", "Polysorbate 20",
        "Dimethicone", "Dimethiconol",
        "Dimethicone/Vinyl Dimethicone Crosspolymer", "Propanediol",
        "Ethylhexylglycerin", "Stearyl Behenate",
        "Polyglyceryl-3 Methylglucose Distearate",
        "Hydroxypropyl Bispalmitamide MEA", "Inulin Lauryl Carbamate",
        "Alcohol", "1,2-Hexanediol", "Caprylyl Glycol", "Carbomer",
        "Tromethamine", "Disodium EDTA", "Phenoxyethanol", "Fragrance",
        "Blue 1",
    ]),
    ("Innisfree", "Green Tea Seed Serum", [
        "Camellia Sinensis (Green Tea) Leaf Extract", "Propanediol",
        "Glycerin", "Alcohol", "Betaine", "1,2-Hexanediol",
        "Camellia Sinensis (Green Tea) Seed Oil", "Dextrin",
        "Saccharide Isomerate", "Cetearyl Olivate", "Sorbitan Olivate",
        "Sorbitan Isostearate", "Sucrose",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Ethylhexylglycerin",
        "Water", "Theobroma Cacao (Cocoa) Extract",
        "Ceratonia Siliqua (Carob) Gum", "Tromethamine", "Panthenol",
        "Hydrogenated Lecithin",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Fragrance",
    ]),
    ("Skin1004", "Madagascar Centella Asiatica 100 Ampoule", [
        "Centella Asiatica Extract", "Water", "Glycerin", "Butylene Glycol",
        "1,2-Hexanediol", "Phenoxyethanol", "Cellulose Gum",
    ]),
    ("Anua", "Heartleaf 77% Soothing Toner", [
        "Houttuynia Cordata Extract", "Water", "1,2-Hexanediol", "Glycerin",
        "Betaine", "Panthenol", "Saccharum Officinarum Extract",
        "Portulaca Oleracea Extract", "Butylene Glycol",
        "Vitex Agnus Castus Extract", "Chamomilla Recutita Flower Extract",
        "Arctium Lappa Root Extract", "Phellinus Linteus Extract",
        "Vitis Vinifera Fruit Extract", "Pyrus Malus Fruit Extract",
        "Centella Asiatica Extract", "Isopentyldiol", "Methylpropanediol",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Tromethamine",
        "Disodium EDTA",
    ]),
    ("Some By Mi", "AHA-BHA-PHA 30 Days Miracle Toner", [
        "Water", "Butylene Glycol", "Dipropylene Glycol", "Glycerin",
        "Niacinamide", "Melaleuca Alternifolia (Tea Tree) Leaf Water",
        "Polyglyceryl-4 Caprate", "Carica Papaya (Papaya) Fruit Extract",
        "Lens Esculenta (Lentil) Seed Extract",
        "Hamamelis Virginiana (Witch Hazel) Extract",
        "Nelumbo Nucifera Flower Extract", "Swiftlet Nest Extract",
        "Sodium Hyaluronate", "Fructan", "Allantoin", "Adenosine",
        "Hydroxyethyl Urea", "Xylitol", "Salicylic Acid", "Lactobionic Acid",
        "Citric Acid", "Sodium Citrate", "1,2-Hexanediol", "Benzyl Glycol",
        "Ethylhexylglycerin", "Raspberry Ketone",
        "Mentha Piperita (Peppermint) Oil",
    ]),
    ("Pyunkang Yul", "Essence Toner", [
        "Astragalus Membranaceus Root Extract", "1,2-Hexanediol",
        "Butylene Glycol", "Bis-PEG-18 Methyl Ether Dimethyl Silane",
        "Hydroxyethylcellulose", "Carbomer", "Arginine",
    ]),
    ("Beauty of Joseon", "Glow Serum Propolis Niacinamide", [
        "Propolis Extract", "Dipropylene Glycol", "Glycerin",
        "Butylene Glycol", "Water", "Niacinamide", "1,2-Hexanediol",
        "Melia Azadirachta Flower Extract", "Melia Azadirachta Leaf Extract",
        "Sodium Hyaluronate", "Curcuma Longa (Turmeric) Root Extract",
        "Ocimum Sanctum Leaf Extract", "Theobroma Cacao (Cocoa) Seed Extract",
        "Melaleuca Alternifolia (Tea Tree) Extract",
        "Centella Asiatica Extract", "Corallina Officinalis Extract",
        "Lotus Corniculatus Seed Extract", "Calophyllum Inophyllum Seed Oil",
        "Betaine Salicylate", "Sodium Polyacryloyldimethyl Taurate",
        "Tromethamine", "Polyglyceryl-10 Laurate", "Caprylyl Glycol",
        "Ethylhexylglycerin", "Dextrin", "Pentylene Glycol", "Octanediol",
        "Tocopherol", "Xanthan Gum", "Carbomer",
    ]),
    ("Beauty of Joseon", "Dynasty Cream", [
        "Water", "Glycerin", "Butylene Glycol", "Niacinamide",
        "Dipentaerythrityl Hexa C5-9 Acid Esters", "Sodium Hyaluronate",
        "Xanthan Gum", "Cyclopentasiloxane", "Cyclohexasiloxane",
        "Polyacrylate-13", "Polyisobutene", "Polysorbate 20",
        "Hydrogenated Lecithin", "C14-28 Alkyl Acid", "Stearyl Alcohol",
        "Behenyl Alcohol", "Dimethicone/Vinyl Dimethicone Crosspolymer",
        "Dimethicone", "Adenosine", "Glyceryl Stearate SE",
        "Cetearyl Alcohol", "Polyglyceryl-3 Methylglucose Distearate",
        "Tocopheryl Acetate", "Sodium Polyacrylate",
        "Olea Europaea Fruit Oil", "Helianthus Annuus Seed Oil",
        "Butyrospermum Parkii Butter", "Ceramide NP", "Trehalose",
        "Calendula Officinalis Flower Extract", "Caprylhydroxamic Acid",
        "1,2-Hexanediol", "Raphanus Sativus Leaf Extract",
        "Oryza Sativa Bran Extract", "Cucurbitaceae Extract",
        "Orchid Extract", "Honey Extract", "Panax Ginseng Root Extract",
        "Carthamus Tinctorius Seed Oil", "Phytosphingosine", "Ceteareth-20",
        "Glyceryl Citrate/Lactate/Linoleate/Oleate", "Fragrance",
    ]),
    ("COSRX", "Advanced Snail 92 All In One Cream", [
        "Snail Secretion Filtrate", "Betaine", "Caprylic/Capric Triglyceride",
        "Butylene Glycol", "Cetearyl Olivate", "Sorbitan Olivate",
        "Cetearyl Alcohol", "Carbomer", "Ethyl Hexanediol", "Phenoxyethanol",
        "Arginine", "Dimethicone", "Sodium Polyacrylate",
        "Sodium Hyaluronate", "Allantoin", "Palmitic Acid", "Panthenol",
        "Xanthan Gum", "Stearic Acid", "Adenosine", "Water", "Myristic Acid",
    ]),
    ("Nivea", "Creme", [
        "Water", "Paraffinum Liquidum", "Petrolatum", "Glycerin",
        "Microcrystalline Wax", "Lanolin Alcohol", "Paraffin", "Panthenol",
        "Magnesium Sulfate", "Decyl Oleate", "Octyldodecanol",
        "Aluminum Stearates", "Parfum", "Citric Acid", "Magnesium Stearate",
        "Methylchloroisothiazolinone", "Methylisothiazolinone",
    ]),
    ("Eucerin", "Original Healing Cream", [
        "Water", "Petrolatum", "Mineral Oil", "Ceresin", "Lanolin Alcohol",
        "Phenoxyethanol", "Piroctone Olamine",
    ]),
    ("Cetaphil", "Daily Facial Cleanser", [
        "Water", "Glycerin", "Cocamidopropyl Betaine",
        "Disodium Laureth Sulfosuccinate", "Sodium Cocoamphoacetate",
        "Panthenol", "Niacinamide", "Pantolactone",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Sodium Benzoate",
        "Masking Fragrance", "Sodium Chloride", "Citric Acid",
    ]),
    ("Cetaphil", "Gentle Skin Cleanser", [
        "Water", "Glycerin", "Cetearyl Alcohol", "Panthenol", "Niacinamide",
        "Pantolactone", "Xanthan Gum", "Sodium Cocoyl Isethionate",
        "Sodium Benzoate", "Citric Acid",
    ]),
    ("CeraVe", "Moisturizing Lotion", [
        "Aqua", "Glycerin", "Caprylic/Capric Triglyceride",
        "Cetearyl Alcohol", "Cetyl Alcohol", "Potassium Phosphate",
        "Ceramide NP", "Ceramide AP", "Ceramide EOP", "Carbomer",
        "Dimethicone", "Ceteareth-20", "Behentrimonium Methosulfate",
        "Methylparaben", "Sodium Lauroyl Lactylate", "Cholesterol",
        "Disodium EDTA", "Dipotassium Phosphate", "Propylparaben",
        "Hydrolyzed Hyaluronic Acid", "Phytosphingosine", "Xanthan Gum",
        "Polysorbate 20", "Polyglyceryl-3 Diisostearate",
    ]),
    ("CeraVe", "SA Smoothing Cream", [
        "Aqua", "Urea", "Cetyl Alcohol", "Glyceryl Stearate SE",
        "Cetearyl Alcohol", "Niacinamide", "Butyrospermum Parkii Butter",
        "C12-13 Alkyl Lactate", "PEG-100 Stearate", "Glycerin",
        "Behentrimonium Methosulfate", "Dimethicone", "Triacetin",
        "Ceramide NP", "Ceramide AP", "Ceramide EOP", "Carbomer",
        "Sodium Lactate", "Salicylic Acid", "Sodium Hydroxide",
        "Sodium Lauroyl Lactylate", "Sodium Hyaluronate", "Cholesterol",
        "Phenoxyethanol", "Disodium EDTA", "Capryloyl Salicylic Acid",
        "Hydroxyacetophenone", "Citric Acid", "Lactic Acid",
        "Phytosphingosine", "Xanthan Gum", "Ethylhexylglycerin",
    ]),
    ("Burt's Bees", "Beeswax Lip Balm", [
        "Cera Alba", "Cocos Nucifera Oil", "Helianthus Annuus Seed Oil",
        "Mentha Piperita Oil", "Lanolin", "Tocopherol",
        "Rosmarinus Officinalis Leaf Extract", "Glycine Soja Oil",
        "Canola Oil", "Limonene",
    ]),
    ("Clinique", "Dramatically Different Moisturizing Lotion+", [
        "Water", "Mineral Oil", "Glycerin", "Petrolatum", "Stearic Acid",
        "Glyceryl Stearate", "Sesamum Indicum (Sesame) Oil", "Urea",
        "Lanolin Alcohol", "Triethanolamine",
        "Hordeum Vulgare (Barley) Extract",
        "Cucumis Sativus (Cucumber) Fruit Extract",
        "Helianthus Annuus (Sunflower) Seedcake",
        "Propylene Glycol Dicaprate", "Sodium Hyaluronate", "Butylene Glycol",
        "Pentylene Glycol", "Trisodium EDTA", "Phenoxyethanol", "Yellow 6",
        "Yellow 5", "Red 33",
    ]),
    ("Estee Lauder", "Advanced Night Repair Synchronized Multi-Recovery Complex", [
        "Water", "Bifida Ferment Lysate", "PEG-8", "Propanediol",
        "Bis-PEG-18 Methyl Ether Dimethyl Silane", "Methyl Gluceth-20",
        "Glycereth-26", "PEG-75", "Butylene Glycol",
        "Adansonia Digitata Seed Extract", "Tripeptide-32",
        "Sodium Hyaluronate", "Yeast Extract", "Lactobacillus Ferment",
        "Cola Acuminata Seed Extract", "Anthemis Nobilis Flower Extract",
        "Hydrolyzed Algin", "Pantethine", "Caffeine", "Lecithin",
        "Sodium RNA", "Bisabolol", "Squalane", "Glycerin",
        "Oleth-3 Phosphate", "Caprylyl Glycol", "Oleth-3", "Oleth-5",
        "Choleth-24", "Hydrogenated Lecithin", "Jojoba Wax PEG-120 Esters",
        "Ceteth-24", "Tocopheryl Acetate", "Carbomer", "Triethanolamine",
        "Tetrasodium EDTA", "BHT", "Xanthan Gum", "Potassium Sorbate",
        "Disodium EDTA", "Phenoxyethanol", "Red 4", "Yellow 5",
    ]),
    ("Lancome", "Advanced Genifique Youth Activating Serum", [
        "Water", "Bifida Ferment Lysate", "Glycerin", "Alcohol Denat",
        "Dimethicone", "Hydroxyethylpiperazine Ethane Sulfonic Acid",
        "Ascorbyl Glucoside", "Sodium Hyaluronate", "Sodium Hydroxide",
        "Sodium Benzoate", "Phenoxyethanol", "Adenosine", "Faex Extract",
        "PEG-20 Methyl Glucose Sesquistearate",
        "PEG-60 Hydrogenated Castor Oil", "Salicyloyl Phytosphingosine",
        "Ammonium Polyacryloyldimethyl Taurate", "Limonene", "Xanthan Gum",
        "Caprylyl Glycol", "Disodium EDTA", "Octyldodecanol", "Citronellol",
        "Fragrance",
    ]),
    ("La Mer", "Creme de la Mer Moisturizing Cream", [
        "Algae Extract", "Paraffinum Liquidum", "Petrolatum", "Glycerin",
        "Isohexadecane", "Microcrystalline Wax", "Lanolin Alcohol",
        "Citrus Aurantifolia Extract", "Sesamum Indicum Seed Oil",
        "Eucalyptus Globulus Leaf Oil", "Sesamum Indicum Seed Powder",
        "Medicago Sativa Seed Powder", "Helianthus Annuus Seedcake",
        "Prunus Amygdalus Dulcis Seed Meal", "Sodium Gluconate",
        "Copper Gluconate", "Calcium Gluconate", "Magnesium Gluconate",
        "Zinc Gluconate", "Magnesium Sulfate", "Paraffin",
        "Tocopheryl Succinate", "Niacin", "Water", "Beta-Carotene",
        "Decyl Oleate", "Aluminum Distearate", "Octyldodecanol",
        "Citric Acid", "Cyanocobalamin", "Magnesium Stearate", "Panthenol",
        "Limonene", "Geraniol", "Linalool", "Hydroxycitronellal",
        "Citronellol", "Benzyl Salicylate", "Citral", "Sodium Benzoate",
        "Alcohol Denat", "Fragrance",
    ]),
    ("Kiehl's", "Midnight Recovery Concentrate", [
        "Caprylic/Capric Triglyceride", "Dicaprylyl Carbonate", "Squalane",
        "Rosa Canina Fruit Oil", "Oenothera Biennis Oil",
        "Simmondsia Chinensis Oil", "Coriandrum Sativum Oil", "Tocopherol",
        "Lavandula Angustifolia Oil", "Pelargonium Graveolens Flower Oil",
        "Linalool", "Rosmarinus Officinalis Leaf Oil", "Citronellol",
        "Geraniol", "Lavandula Hybrida Oil", "Cucumis Sativus Extract",
        "Curcuma Longa Extract", "Limonene", "Citral", "Sclareolide",
        "Jasminum Officinale Extract", "Helianthus Annuus Seed Oil",
    ]),
    ("Kiehl's", "Creamy Eye Treatment with Avocado", [
        "Water", "Butyrospermum Parkii Butter", "Butylene Glycol",
        "Tridecyl Stearate", "Isodecyl Salicylate",
        "PEG-30 Dipolyhydroxystearate", "Tridecyl Trimellitate",
        "Persea Gratissima Oil", "Isocetyl Stearoyl Stearate",
        "Propylene Glycol", "Dipentaerythrityl Hexacaprylate/Hexacaprate",
        "Sorbitan Sesquioleate", "Magnesium Sulfate", "Phenoxyethanol",
        "Hydrogenated Castor Oil", "Sodium PCA", "Ozokerite", "Methylparaben",
        "Tocopheryl Acetate", "Isopropyl Palmitate", "Disodium EDTA",
        "Copper PCA", "Butylparaben", "Ethylparaben", "Propylparaben",
        "Zea Mays Oil", "Beta-Carotene",
    ]),
    ("Kiehl's", "Calendula Herbal Extract Toner", [
        "Water", "Propylene Glycol", "Propanediol", "Phenoxyethanol",
        "Chlorphenesin", "Arctium Lappa Root Extract", "Disodium EDTA",
        "Calendula Officinalis Flower Extract",
        "Calendula Officinalis Flower", "Hydrolyzed Corn Starch", "Allantoin",
        "Hedera Helix Extract", "Glycerin",
        "Althaea Officinalis Root Extract", "Sodium Hydroxide", "Citric Acid",
    ]),
    ("Drunk Elephant", "B-Hydra Intensive Hydration Serum", [
        "Water", "Coconut Alkanes",
        "Ammonium Acryloyldimethyltaurate/VP Copolymer", "Glycerin",
        "Pentylene Glycol", "Sclerocarya Birrea Seed Oil",
        "Wheat Amino Acids", "Ananas Sativus (Pineapple) Fruit Extract",
        "Berberis Vulgaris Root Extract",
        "Citrullus Lanatus (Watermelon) Fruit Extract",
        "Lens Esculenta (Lentil) Fruit Extract",
        "Pyrus Malus (Apple) Fruit Extract", "Coco-Caprylate/Caprate",
        "Panthenol", "Sodium PCA", "Sodium Hyaluronate Crosspolymer",
        "Dipotassium Glycyrrhizate", "Niacinamide", "Cyclodextrin",
        "Sodium Hyaluronate", "Sodium Lactate", "Phenoxyethanol",
        "Hydroxyproline", "Trisodium Ethylenediamine Disuccinate",
        "Citric Acid", "Caprylyl Glycol", "Chlorphenesin",
        "Ethylhexylglycerin",
    ]),
    ("Drunk Elephant", "T.L.C. Sukari Babyfacial", [
        "Water", "Glycolic Acid",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Glycerin", "Sodium Hydroxide", "Salicylic Acid",
        "Aloe Barbadensis Leaf Extract", "Camellia Oleifera Leaf Extract",
        "Lactobacillus/Pumpkin Ferment Extract",
        "Lactobacillus/Punica Granatum Fruit Ferment Extract",
        "Opuntia Ficus-Indica Extract", "Pyrus Malus Fruit Extract",
        "Silybum Marianum Seed Extract", "Saccharomyces Cerevisiae Extract",
        "Vitis Vinifera Juice Extract", "Camellia Sinensis Leaf Powder",
        "Cicer Arietinum Seed Powder", "Sclerocarya Birrea Seed Oil",
        "Passiflora Edulis Seed Oil",
        "Leuconostoc/Radish Root Ferment Filtrate",
        "Sodium Hyaluronate Crosspolymer", "Sodium PCA", "Allantoin",
        "Dipotassium Glycyrrhizate", "Dextrin", "Polydextrose",
        "Sorbitan Isostearate", "Amylopectin", "Niacinamide",
        "Phytosphingosine", "Lactic Acid", "Propanediol", "Citric Acid",
        "Titanium Dioxide", "Trisodium Ethylenediamine Disuccinate",
        "Polysorbate 60", "Caprylyl Glycol", "Chlorphenesin",
        "Phenoxyethanol",
    ]),
    ("Sunday Riley", "Luna Sleeping Night Oil", [
        "Persea Gratissima Oil", "Vitis Vinifera Seed Oil",
        "Rubus Fruticosus Seed Oil", "Salvia Hispanica Seed Oil",
        "Dimethyl Isosorbide", "Hydroxypinacolone Retinoate",
        "Chamomilla Recutita Flower Oil", "Tanacetum Annuum Flower Oil",
        "Anthemis Nobilis Flower Oil", "Eriocephalus Punctulatus Oil",
        "Citrus Aurantium Amara Flower Oil", "Citrus Aurantium Dulcis Oil",
        "Cananga Odorata Flower Oil", "Vetivera Zizanoides Root Oil",
        "Helianthus Annuus Seed Oil", "Rosmarinus Officinalis Leaf Extract",
        "CI 61565", "CI 60725",
    ]),
    ("Sunday Riley", "CEO 15 Percent Vitamin C Brightening Serum", [
        "Water", "Tetrahexyldecyl Ascorbate", "Squalane", "PEG-8 Beeswax",
        "Hydrogenated Polydecene", "Polyglyceryl-6 Distearate",
        "PPG-12/SMDI Copolymer", "Phenoxyethanol", "Acetamidoethoxyethanol",
        "Jojoba Esters",
        "Sodium Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Glycine Soja Sterols", "Tocopherol", "Glycolic Acid",
        "Caprylyl Glycol", "Sodium Phytate", "Citrus Aurantium Dulcis Oil",
        "Chlorphenesin", "Cera Alba", "Glycerin", "Isosqualane",
        "C30 Hydrocarbons", "Saccharide Isomerate",
    ]),
    ("Tatcha", "The Water Cream", [
        "Water",
        "Saccharomyces/Camellia Sinensis Leaf/Cladosiphon Okamuranus/Rice Ferment Filtrate",
        "Dimethicone", "Propanediol", "Glycerin", "Diglycerin",
        "Diphenylsiloxy Phenyl Trimethicone", "Gold",
        "Belamcanda Chinensis Root Extract", "Rosa Multiflora Fruit Extract",
        "Houttuynia Cordata Extract", "Sophora Angustifolia Root Extract",
        "Sodium Hyaluronate", "Lecithin", "Pistacia Lentiscus Gum",
        "Sodium Chloride", "Sodium Citrate", "Mica",
        "PEG-9 Polydimethylsiloxyethyl Dimethicone",
        "Dimethicone/PEG-10/15 Crosspolymer",
        "Dimethicone/Phenyl Vinyl Dimethicone Crosspolymer", "Disodium EDTA",
        "Tin Oxide", "Titanium Dioxide", "Butylene Glycol",
        "Ethylhexylglycerin", "Parfum", "Alcohol", "Phenoxyethanol",
    ]),
    ("Tatcha", "Violet-C Brightening Serum", [
        "Water", "Bis-Glyceryl Ascorbate",
        "Saccharomyces/Camellia Sinensis Leaf/Cladosiphon Okamuranus/Rice Ferment Filtrate",
        "Propanediol", "Butylene Glycol", "Glycerin",
        "Ascorbyl Tetraisopalmitate", "Angelica Acutiloba Root Extract",
        "Callicarpa Japonica Fruit Extract", "Prunus Mume Fruit Extract",
        "Crataegus Cuneata Fruit Extract", "Pyrus Malus Fruit Extract",
        "Citrus Paradisi Fruit Extract", "Citrus Aurantium Dulcis Juice",
        "Citrus Limon Juice", "Citrus Aurantifolia Juice",
        "Glycyrrhiza Glabra Root Extract",
        "Scutellaria Baicalensis Root Extract",
        "Artemisia Capillaris Flower Extract", "Morus Alba Root Extract",
        "Ziziphus Jujuba Fruit Extract", "Sodium Hyaluronate", "Lactic Acid",
        "Sodium Citrate", "Dipotassium Glycyrrhizate",
        "Ammonium Acryloyldimethyltaurate/Carboxyethyl Acrylate Crosspolymer",
        "Disodium EDTA", "PPG-6-Decyltetradeceth-30", "Ethylhexylglycerin",
        "Phenoxyethanol",
    ]),
    ("Tatcha", "Luminous Dewy Skin Mist", [
        "Water", "Glycerin", "Squalane", "Cyclopentasiloxane", "Propanediol",
        "Triethylhexanoin", "Camellia Japonica Seed Oil", "Inositol",
        "Algae Extract", "Sericin",
        "Glycyrrhiza Glabra (Licorice) Root Extract",
        "Oryza Sativa (Rice) Germ Oil",
        "Camellia Sinensis (Green Tea) Leaf Extract",
        "Chondrus Crispus (Red Algae) Extract", "Panax Ginseng Root Extract",
        "Royal Jelly Extract", "Zizyphus Jujuba Fruit Extract",
        "Thymus Serpillum (Thyme) Extract",
        "Scutellaria Baicalensis Root Extract",
        "Polyglyceryl-2 Diisostearate", "PPG-5-Ceteth-10 Phosphate",
        "Trideceth-12", "Sodium Lauroyl Lactylate", "Sorbitan Stearate",
        "Ethylhexylglycerin", "Behenyl Alcohol", "Glyceryl Stearate SE",
        "Fragrance", "Sodium Hyaluronate", "Alcohol", "Phenoxyethanol",
    ]),
    ("Paula's Choice", "10 Percent Azelaic Acid Booster", [
        "Water", "Azelaic Acid", "C12-15 Alkyl Benzoate",
        "Caprylic/Capric Triglyceride", "Methyl Glucose Sesquistearate",
        "Glycerin", "Cetearyl Alcohol", "Glyceryl Stearate", "Dimethicone",
        "Salicylic Acid", "Adenosine",
        "Glycyrrhiza Glabra (Licorice) Root Extract",
        "Boerhavia Diffusa Root Extract", "Allantoin", "Bisabolol",
        "Cyclopentasiloxane", "Xanthan Gum", "Sclerotium Gum", "Propanediol",
        "Butylene Glycol", "Phenoxyethanol",
    ]),
    ("Paula's Choice", "10 Percent Niacinamide Booster", [
        "Water", "Niacinamide", "Acetyl Glucosamine", "Ascorbyl Glucoside",
        "Butylene Glycol", "Phospholipids", "Sodium Hyaluronate", "Allantoin",
        "Boerhavia Diffusa Root Extract", "Glycerin",
        "Dipotassium Glycyrrhizate", "Glycyrrhiza Glabra Root Extract",
        "Epigallocatechin Gallate", "Beta-Glucan", "Panthenol", "Carnosine",
        "Genistein", "Citric Acid", "Sodium Citrate", "Sodium Hydroxide",
        "Xanthan Gum", "Ethylhexylglycerin", "Polysorbate 20",
        "Trisodium Ethylenediamine Disuccinate", "Pentylene Glycol",
        "Caprylyl Glycol", "Phenoxyethanol",
    ]),
    ("Differin", "Adapalene Gel 0.1 Percent Acne Treatment", [
        "Carbomer 940", "Edetate Disodium", "Methylparaben", "Poloxamer 182",
        "Propylene Glycol", "Purified Water", "Sodium Hydroxide",
    ]),
    ("Mario Badescu", "Drying Lotion", [
        "Isopropyl Alcohol", "Aqua", "Calamine", "Camphor", "Sulfur",
        "Zinc Oxide", "Talc", "Glycerin", "Salicylic Acid",
        "Titanium Dioxide",
    ]),
    ("Biossance", "Squalane + Vitamin C Rose Oil", [
        "Squalane", "Pistacia Lentiscus (Mastic) Gum",
        "Rosa Damascena Flower Extract", "Tetrahexyldecyl Ascorbate",
        "Caprylic/Capric Triglyceride", "Geraniol",
    ]),
    ("Biossance", "Squalane + Copper Peptide Rapid Plumping Serum", [
        "Water", "Glycerin", "Propanediol", "Squalane", "Sodium Hyaluronate",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Copper Tripeptide-1", "Acmella Oleracea Extract", "Ectoin",
        "Tetrapeptide-30", "Palmitoyl Hexapeptide-52", "Copper PCA",
        "Panthenol", "Sodium Polyglutamate", "Camellia Sinensis Leaf Extract",
        "Aloe Barbadensis Flower Extract",
        "Passiflora Incarnata Flower Extract",
        "Melia Azadirachta Leaf Extract", "Solanum Melongena Fruit Extract",
        "Curcuma Longa Root Extract", "Ocimum Basilicum Flower/Leaf Extract",
        "Coccinia Indica Fruit Extract", "Melia Azadirachta Flower Extract",
        "Ocimum Sanctum Leaf Extract", "Corallina Officinalis Extract",
        "Polyacrylate Crosspolymer-6", "Acacia Senegal Gum", "Xanthan Gum",
        "Phenoxyethanol", "Ethylhexylglycerin", "Citric Acid",
        "Caprylyl Glycol",
    ]),
    ("Herbivore", "Bakuchiol Retinol Alternative Smoothing Serum", [
        "Aqua", "Aloe Barbadensis Leaf Water", "Glycerin", "Bakuchiol",
        "Leuconostoc/Radish Root Ferment Filtrate",
        "Vaccinium Angustifolium (Blueberry) Fruit Extract",
        "Populus Tremuloides Bark Extract", "Gluconolactone",
        "Amethyst Extract", "Vaccinium Myrtillus Fruit Extract",
        "Sodium Phytate", "Tremella Fuciformis Sporocarp Extract",
        "Melia Azadirachta Leaf Extract", "Melia Azadirachta Flower Extract",
        "Amino Esters-1", "Coccinia Indica Fruit Extract",
        "Solanum Melongena (Eggplant) Fruit Extract",
        "Aloe Barbadensis Flower Extract", "Ocimum Sanctum Leaf Extract",
        "Curcuma Longa (Turmeric) Root Extract",
        "Corallina Officinalis Extract",
    ]),
    ("The Ordinary", "Buffet", [
        "Aqua", "Glycerin", "Lactococcus Ferment Lysate",
        "Acetyl Hexapeptide-8", "Pentapeptide-18", "Palmitoyl Tripeptide-1",
        "Palmitoyl Tetrapeptide-7", "Palmitoyl Tripeptide-38",
        "Dipeptide Diaminobutyroyl Benzylamide Diacetate",
        "Acetylarginyltryptophyl Diphenylglycine",
        "Sodium Hyaluronate Crosspolymer", "Sodium Hyaluronate", "Allantoin",
        "Glycine", "Alanine", "Serine", "Valine", "Isoleucine", "Proline",
        "Threonine", "Histidine", "Phenylalanine", "Arginine",
        "Aspartic Acid", "Trehalose", "Fructose", "Glucose", "Maltose",
        "Urea", "Sodium PCA", "PCA", "Sodium Lactate", "Citric Acid",
        "Hydroxypropyl Cyclodextrin", "Sodium Chloride", "Sodium Hydroxide",
        "Butylene Glycol", "Pentylene Glycol", "Acacia Senegal Gum",
        "Xanthan Gum", "Carbomer", "Polysorbate 20", "PPG-26-Buteth-26",
        "PEG-40 Hydrogenated Castor Oil",
        "Trisodium Ethylenediamine Disuccinate", "Ethoxydiglycol",
        "Sodium Benzoate", "Caprylyl Glycol", "Ethylhexylglycerin",
        "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("The Ordinary", "Caffeine Solution 5% + EGCG", [
        "Aqua", "Caffeine", "Maltodextrin", "Glycerin", "Propanediol",
        "Epigallocatechin Gallatyl Glucoside", "Gallyl Glucoside",
        "Hyaluronic Acid", "Oxidized Glutathione", "Melanin",
        "Glycine Soja Seed Extract", "Pentylene Glycol",
        "Hydroxyethylcellulose", "Polyacrylate Crosspolymer-6", "Xanthan Gum",
        "Lactic Acid", "Dehydroacetic Acid",
        "Trisodium Ethylenediamine Disuccinate", "Propyl Gallate",
        "Dimethyl Isosorbide", "Benzyl Alcohol", "1,2-Hexanediol",
        "Ethylhexylglycerin", "Phenoxyethanol", "Caprylyl Glycol",
    ]),
    ("The Ordinary", "Alpha Arbutin 2% + HA", [
        "Aqua", "Alpha-Arbutin", "Polyacrylate Crosspolymer-6",
        "Hydrolyzed Sodium Hyaluronate", "Propanediol", "PPG-26-Buteth-26",
        "PEG-40 Hydrogenated Castor Oil", "Lactic Acid",
        "Trisodium Ethylenediamine Disuccinate", "Ethoxydiglycol",
        "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("The Ordinary", "Argireline Solution 10%", [
        "Aqua", "Propanediol", "Acetyl Hexapeptide-8",
        "Trisodium Ethylenediamine Disuccinate", "Gellan Gum",
        "Sodium Chloride", "Isoceteth-20", "Dimethyl Isosorbide",
        "Potassium Sorbate", "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("First Aid Beauty", "Ultra Repair Cream", [
        "Water", "Stearic Acid", "Glycerin", "C12-15 Alkyl Benzoate",
        "Caprylic/Capric Triglyceride", "Glyceryl Stearate SE",
        "Glyceryl Stearate", "Cetearyl Alcohol",
        "Butyrospermum Parkii Butter", "Dimethicone", "Squalane", "Allantoin",
        "Camellia Sinensis Leaf Extract", "Caprylyl Glycol", "Ceramide 3",
        "Chrysanthemum Parthenium Extract", "Colloidal Oatmeal",
        "Disodium EDTA", "Eucalyptus Globulus Leaf Oil",
        "Glycyrrhiza Glabra Root Extract", "Sodium Hydroxide", "Xanthan Gum",
        "Phenoxyethanol",
    ]),
    ("Drunk Elephant", "Lala Retro Whipped Cream", [
        "Water", "Glycerin", "Caprylic/Capric Triglyceride",
        "Isopropyl Isostearate",
        "Pseudozyma Epicola/Camellia Sinensis Seed Oil/Glucose/Glycine Soja (Soybean) Meal/Malt Extract/Yeast Extract Ferment Filtrate",
        "Glyceryl Stearate SE", "Cetearyl Alcohol", "Palmitic Acid",
        "Stearic Acid", "Pentylene Glycol",
        "Plantago Lanceolata Leaf Extract", "Adansonia Digitata Seed Oil",
        "Citrullus Lanatus (Watermelon) Seed Oil",
        "Passiflora Edulis Seed Oil", "Schinziophyton Rautanenii Kernel Oil",
        "Sclerocarya Birrea Seed Oil",
        "Polyglyceryl-6 Ximenia Americana Seedate", "Cholesterol",
        "Ceramide AP", "Ceramide EOP", "Sodium Hyaluronate Crosspolymer",
        "Ceramide NP", "Phytosphingosine", "Ceteareth-20",
        "Trisodium Ethylenediamine Disuccinate", "Tocopherol",
        "Sodium Lauroyl Lactylate", "Sodium Hydroxide", "Citric Acid",
        "Carbomer", "Xanthan Gum", "Caprylyl Glycol", "Chlorphenesin",
        "Phenoxyethanol", "Ethylhexylglycerin",
    ]),
    ("Dove", "Deep Moisture Body Wash", [
        "Aqua", "Cocamidopropyl Betaine",
        "Sodium Hydroxypropyl Starch Phosphate", "Lauric Acid",
        "Sodium Lauroyl Glycinate", "Sodium Lauroyl Isethionate",
        "Hydrogenated Soybean Oil", "Glycine Soja (Soybean) Oil",
        "Helianthus Annuus (Sunflower) Seed Oil", "Sodium Chloride",
        "Glycerin", "Parfum", "Guar Hydroxypropyltrimonium Chloride",
        "DMDM Hydantoin", "Stearic Acid", "Citric Acid", "BHT",
        "Tetrasodium EDTA", "Methylisothiazolinone",
        "Iodopropynyl Butylcarbamate",
    ]),
    ("Drunk Elephant", "Kamili Cream Body Cleanser", [
        "Water", "Sodium Laurylglucosides Hydroxypropylsulfonate",
        "Coco-Glucoside", "Glycerin", "Cocamidopropyl Betaine",
        "Sodium Methyl Cocoyl Taurate", "Sodium Chloride",
        "Sclerocarya Birrea Seed Oil", "Coconut Alkanes",
        "Passiflora Edulis Seed Oil", "Plukenetia Volubilis Seed Oil",
        "Prunus Amygdalus Dulcis (Sweet Almond) Oil",
        "Caprylic/Capric Triglyceride",
        "Cassia Hydroxypropyltrimonium Chloride", "Carbomer", "Sodium PCA",
        "Panthenol", "Glycol Distearate", "Sodium Lactate",
        "Helianthus Annuus (Sunflower) Seed Oil",
        "Glycine Soja (Soybean) Oil", "PCA", "Alanine", "Arginine", "Glycine",
        "Histidine", "Isoleucine", "Phenylalanine", "Proline", "Serine",
        "Threonine", "Valine", "Coco-Caprylate/Caprate", "Aspartic Acid",
        "Prunus Amygdalus Dulcis (Sweet Almond) Seed Extract", "Benzoic Acid",
        "Phenoxyethanol", "Dehydroacetic Acid", "Sodium Acetate",
    ]),
    ("CeraVe", "Hydrating Body Wash", [
        "Water", "Cocamidopropyl Betaine", "White Petrolatum", "Lauric Acid",
        "Sodium Cocoyl Glycinate", "Glycerin", "Glycine Soja (Soybean) Oil",
        "Urea", "Stearic Acid", "Sodium Cocoyl Isethionate",
        "Sodium Hydroxypropyl Starch Phosphate", "Sodium Lauroamphoacetate",
        "Sodium Methyl Cocoyl Taurate", "Sodium Chloride", "Ceramide 3",
        "Ceramide 6 II", "Ceramide 1", "Hyaluronic Acid", "Phenoxyethanol",
        "Guar Hydroxypropyltrimonium Chloride", "Sodium Hydroxide",
        "Sodium PCA", "Ophiopogon Japonicus Root Extract", "Tetrasodium EDTA",
        "Ethylhexylglycerin", "Sodium Lauroyl Lactylate", "Phytosphingosine",
        "Cholesterol", "Carbomer", "Xanthan Gum",
    ]),
    ("Aveeno", "Skin Relief Body Wash Fragrance Free", [
        "Water", "Glycerin", "Cocamidopropyl Betaine",
        "Sodium Laureth Sulfate", "Avena Sativa (Oat) Kernel Flour",
        "Coriandrum Sativum (Coriander) Fruit/Leaf Extract",
        "Elettaria Cardamomum Seed Extract",
        "Commiphora Myrrha Leaf Cell Extract",
        "Hydroxypropyltrimonium Hydrolyzed Wheat Protein",
        "Hydroxypropyltrimonium Hydrolyzed Wheat Starch",
        "PEG-20 Almond Glycerides", "Guar Hydroxypropyltrimonium Chloride",
        "Tetrasodium EDTA", "Glycol Distearate", "Polyquaternium-10",
        "Quaternium-15", "Myristyl Alcohol", "Citric Acid",
    ]),
    ("The Inkey List", "Oat Cleansing Balm", [
        "Prunus Amygdalus Dulcis Oil", "Cetearyl Alcohol",
        "PEG-6 Caprylic/Capric Glycerides", "Avena Sativa Kernel Oil",
        "Candelilla Cera", "Silica", "Sorbitan Stearate", "Tribehenin",
        "PEG-60 Almond Glycerides", "Avena Sativa Kernel Flour", "Aqua",
        "Benzyl Alcohol", "Phenoxyethanol", "Lecithin", "1,2-Hexanediol",
        "Ascorbyl Palmitate", "Tocopherol", "Biosaccharide Gum-4",
        "Helianthus Annuus Seed Oil",
    ]),
    ("The Ordinary", "100% Organic Cold-Pressed Rose Hip Seed Oil", [
        "Rosa Canina Seed Oil",
    ]),
    ("The Ordinary", "100% Plant-Derived Squalane", [
        "Squalane",
    ]),
    ("The Ordinary", "100% Organic Virgin Sea-Buckthorn Fruit Oil", [
        "Hippophae Rhamnoides Fruit Oil",
    ]),
    ("The Ordinary", "100% Organic Virgin Chia Seed Oil", [
        "Salvia Hispanica Seed Oil",
    ]),
    ("Josie Maran", "100% Pure Argan Oil", [
        "Argania Spinosa Kernel Oil",
    ]),
    ("Weleda", "Skin Food", [
        "Water", "Helianthus Annuus (Sunflower) Seed Oil", "Lanolin",
        "Prunus Amygdalus Dulcis (Sweet Almond) Oil", "Alcohol", "Beeswax",
        "Glyceryl Linoleate", "Hydrolyzed Beeswax", "Fragrance",
        "Viola Tricolor Extract",
        "Rosmarinus Officinalis (Rosemary) Leaf Extract",
        "Chamomilla Recutita (Matricaria) Flower Extract",
        "Calendula Officinalis Flower Extract", "Cholesterol", "Limonene",
        "Linalool", "Geraniol", "Citral", "Coumarin",
    ]),
    ("Herbivore", "Emerald Deep Moisture Glow Oil", [
        "Squalane", "Cannabis Sativa (Hemp) Seed Oil",
        "Caprylic/Capric Triglyceride",
        "Withania Somnifera (Ashwagandha) Leaf Extract",
        "Helianthus Annuus (Sunflower) Seed Oil",
        "Lentinus Edodes (Shiitake) Extract",
        "Limnanthes Alba (Meadowfoam) Seed Oil", "Borago Officinalis",
        "Tocopheryl Acetate", "Melia Azadirachta Leaf Extract",
        "Melia Azadirachta Flower Extract", "Amino Esters-1",
        "Coccinia Indica Fruit Extract",
        "Solanum Melongena (Eggplant) Fruit Extract",
        "Aloe Barbadensis Flower Extract", "Ocimum Sanctum Leaf Extract",
        "Ocimum Basilicum (Basil) Flower/Leaf Extract",
        "Curcuma Longa (Turmeric) Root Extract",
        "Corallina Officinalis Extract",
    ]),
    ("Jurlique", "Skin Balancing Face Oil", [
        "Carthamus Tinctorius (Safflower) Seed Oil",
        "Caprylic/Capric Triglyceride", "Persea Gratissima (Avocado) Oil",
        "Macadamia Ternifolia Seed Oil", "Rosa Canina Fruit Oil",
        "Simmondsia Chinensis (Jojoba) Seed Oil",
        "Butyrospermum Parkii (Shea Butter) Oil",
        "Oenothera Biennis (Evening Primrose) Oil",
        "Glycine Soja (Soybean) Oil",
        "Chamomilla Recutita (Matricaria) Flower Extract",
        "Calendula Officinalis Flower Extract",
        "Althaea Officinalis Root Extract", "Rosa Gallica Flower Extract",
        "Bellis Perennis (Daisy) Flower Extract",
        "Echinacea Purpurea Extract", "Viola Odorata Extract",
        "Viola Tricolor Extract", "Symphytum Officinale Leaf Extract",
        "Daucus Carota Sativa (Carrot) Root Extract", "Tocopherol",
        "Retinyl Palmitate", "Beta-Carotene", "Fragrance", "Benzyl Alcohol",
        "Cinnamyl Alcohol", "Citral", "Eugenol", "Coumarin",
        "Benzyl Salicylate", "Geraniol", "Linalool", "Benzyl Benzoate",
        "Citronellol", "Hexyl Cinnamal", "Limonene",
    ]),
    ("Mario Badescu", "Rose Hips Nourishing Oil", [
        "Aqua", "Butylene Glycol", "Rosa Canina Fruit Extract", "Glycerin",
        "Rosa Canina Fruit Oil", "Propylene Glycol",
        "PEG-25 Hydrogenated Castor Oil", "PEG-40 Hydrogenated Castor Oil",
        "Hexylene Glycol", "Methylparaben", "Propylparaben",
        "Diazolidinyl Urea", "Caramel",
    ]),
    ("Indie Lee", "Squalane Facial Oil", [
        "Squalane",
    ]),
    ("Eminence", "Facial Recovery Oil", [
        "Olea Europaea Fruit Oil", "Sesamum Indicum Seed Oil",
        "Salvia Officinalis Extract", "Coriandrum Sativum Extract",
        "Melaleuca Alternifolia Leaf Oil", "Tocopherol",
        "Ruta Graveolens Extract", "Eucalyptus Globulus Leaf Oil",
        "Rosmarinus Officinalis Leaf Oil", "Cananga Odorata Flower Oil",
        "Salvia Sclarea Oil",
    ]),
    ("Drunk Elephant", "Virgin Marula Luxury Facial Oil", [
        "Sclerocarya Birrea Seed Oil",
    ]),
    ("Tata Harper", "Retinoic Nutrient Face Oil", [
        "Rosa Rubiginosa Seed Oil", "Olea Europaea (Olive) Oil",
        "Simmondsia Chinensis (Jojoba) Seed Oil",
        "Prunus Armeniaca (Apricot) Kernel Oil",
        "Sambucus Nigra Fruit Extract",
        "Calendula Officinalis (Calendula) Flower Extract",
        "Borago Officinalis (Borage) Leaf Extract",
        "Medicago Sativa (Alfalfa) Extract",
        "Arnica Montana (Arnica) Extract",
        "Tilia Europaea (Linden) Leaf/Flower Extract", "Aroma",
        "Benzyl Alcohol", "Citral", "Citronellol", "Geraniol", "Limonene",
        "Linalool",
    ]),
    ("Pai", "Rosehip Bioregenerate Oil", [
        "Rosa Canina Seed Extract", "Rosa Canina Fruit Extract", "Tocopherol",
        "Rosmarinus Officinalis Leaf Extract", "Squalene", "Beta-Sitosterol",
    ]),
    ("SK-II", "Facial Treatment Essence", [
        "Galactomyces Ferment Filtrate", "Butylene Glycol",
        "Pentylene Glycol", "Water", "Sodium Benzoate", "Methylparaben",
        "Sorbic Acid",
    ]),
    ("Hada Labo", "Premium Hydrating Lotion", [
        "Water", "Butylene Glycol", "Hydroxyethyl Urea", "Pentylene Glycol",
        "PPG-10 Methyl Glucose Ether", "Dipropylene Glycol", "Diglycerin",
        "Triethyl Citrate", "PEG-32", "Carbomer", "PEG-75", "Phenoxyethanol",
        "Glycosyl Trehalose", "Disodium Succinate", "Sorbitol", "Propanediol",
        "Sodium Hyaluronate", "Hydrogenated Starch Hydrolysate",
        "Diethoxyethyl Succinate", "Potassium Hydroxide", "Succinic Acid",
        "Disodium EDTA", "Polyquaternium-51", "Caprylhydroxamic Acid",
        "Hydroxyethylcellulose", "Xanthan Gum",
        "Sodium Acetylated Hyaluronate",
        "Aphanothece Sacrum Exopolysaccharides",
        "Lactococcus/Hyaluronic Acid Ferment Filtrate",
        "Hydroxypropyltrimonium Hyaluronate",
        "Sodium Hyaluronate Crosspolymer",
    ]),
    ("Hada Labo", "Gokujyun Premium Hyaluronic Acid Lotion", [
        "Water", "Butylene Glycol", "Glycerin", "PPG-10 Methyl Glucose Ether",
        "Hydroxyethyl Urea", "Sodium Acetylated Hyaluronate",
        "Sodium Hyaluronate", "Hydrolyzed Hyaluronic Acid",
        "Hydroxypropyltrimonium Hyaluronate",
        "Sodium Hyaluronate Crosspolymer",
        "Aphanothece Sacrum Polysaccharide",
        "Hydrogenated Starch Hydrolysate", "Glycosyl Trehalose", "Diglycerin",
        "Sorbitol", "Pentylene Glycol", "Triethyl Citrate", "Carbomer",
        "Polyquaternium-51", "PEG-32", "PEG-75",
        "Ammonium Acrylates Copolymer", "Disodium EDTA",
        "Potassium Hydroxide", "Diethoxyethyl Succinate",
        "Disodium Succinate", "Succinic Acid", "Phenoxyethanol",
        "Methylparaben",
    ]),
    ("Naturium", "Niacinamide Serum 12% Plus Zinc 2%", [
        "Water", "Niacinamide", "Propanediol", "Glycerin", "Zinc PCA",
        "Polyacrylate Crosspolymer-11", "Sodium Hyaluronate",
        "Tocopheryl Acetate", "Caprylyl Glycol", "Dimethicone",
        "Hexylene Glycol", "Xanthan Gum", "Glyceryl Polyacrylate",
        "Potassium Sorbate", "Citric Acid", "Phenoxyethanol",
    ]),
    ("Naturium", "Quadruple Hyaluronic Acid Serum 5%", [
        "Aqua", "Glycerin", "Propanediol", "Hydrolyzed Hyaluronic Acid",
        "Sodium Hyaluronate", "Apricot Kernel Oil Polyglyceryl-6 Esters",
        "Polyglyceryl-6 Oleate", "Caprylyl Glycol", "Polyglyceryl-10 Oleate",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Magnolol",
        "Kaempferol", "Tetrahexyldecyl Ascorbate", "Glycolipids",
        "Glycine Soja (Soybean) Sterols", "Tocopheryl Acetate",
        "Phenoxyethanol", "Sorbitan Palmate", "Potassium Sorbate",
        "Sodium Hydroxide", "Glyceryl Polyacrylate", "Xanthan Gum",
        "Hexylene Glycol",
    ]),
    ("Goodal", "Green Tangerine Vita C Dark Spot Serum", [
        "Citrus Tangerina Extract", "Butylene Glycol", "1,2-Hexanediol",
        "Dipropylene Glycol", "Methyl Gluceth-20", "Aqua", "Arbutin",
        "Glycereth-26", "Nicotinamide", "Chondrus Crispus Extract",
        "Saccharum Officinarum Extract",
        "Citrus Aurantium Bergamia Fruit Oil",
        "Melia Azadirachta Flower Extract", "Melia Azadirachta Leaf Extract",
        "Curcuma Longa Root Extract", "Ocimum Sanctum Leaf Extract",
        "Citrus Medica Limonum Peel Oil", "Lavandula Angustifolia Oil",
        "Cananga Odorata Flower Oil", "Citrus Aurantium Dulcis Extract",
        "Eucalyptus Globulus Leaf Extract", "Corallina Officinalis Extract",
        "Centella Asiatica Extract", "Polygonum Cuspidatum Root Extract",
        "Scutellaria Baicalensis Root Extract",
        "Camellia Sinensis Leaf Extract", "Glycyrrhiza Glabra Root Extract",
        "Anthemis Nobilis Flower Extract",
        "Rosmarinus Officinalis Leaf Extract",
        "Ammonium Acryloyldimethyltaurate/VP Copolymer", "Dexpanthenol",
        "Choleth-24", "Tromethamine", "Ethylhexylglycerin",
        "Hydrolyzed Jojoba Esters", "Allantoin", "Sodium Hyaluronate",
        "Tocopheryl Acetate", "Adenosine", "Ascorbyl Glucoside",
        "Dipotassium Glycyrrhizate", "Maltodextrin", "Saccharide Hydrolysate",
        "Carbomer", "Edetate Disodium",
    ]),
    ("Mamonde", "Rose Water Toner", [
        "Rosa Damascena Flower Water", "Butylene Glycol", "Propanediol",
        "1,2-Hexanediol", "PPG-13-Decyltetradeceth-24", "Carbomer",
        "Ethylhexylglycerin", "Disodium EDTA", "Tromethamine", "Allantoin",
        "Rosa Damascena Flower Extract", "Water", "Sodium Hyaluronate",
        "Hydrolyzed Hyaluronic Acid", "Sodium Hyaluronate Crosspolymer",
        "Hyaluronic Acid", "Sodium Acetylated Hyaluronate",
    ]),
    ("Sulwhasoo", "First Care Activating Serum", [
        "Water", "Alcohol Denat", "Butylene Glycol", "Betaine",
        "1,2-Hexanediol", "Bis-PEG-18 Methyl Ether Dimethyl Silane",
        "Glyceryl Polymethacrylate", "Carbomer",
        "PEG-60 Hydrogenated Castor Oil", "Tromethamine", "Propanediol",
        "Glyceryl Caprylate", "Juglans Regia (Walnut) Seed Extract",
        "Dextrin", "Theobroma Cacao (Cocoa) Extract",
        "Scutellaria Baicalensis Root Extract", "Fragrance",
        "Ethylhexylglycerin", "Adenosine", "Limonene", "Methyl Trimethicone",
        "Disodium EDTA", "Xanthan Gum", "Cellulose Gum", "Carrageenan",
        "Honey", "Madecassoside", "Rehmannia Glutinosa Root Extract",
        "Pentylene Glycol", "Ophiopogon Japonicus Root Extract",
        "Paeonia Lactiflora Root Extract", "Lilium Candidum Bulb Extract",
        "Linalool", "Lycium Chinense Fruit Extract",
        "Polygonatum Odoratum Rhizome Extract", "Biosaccharide Gum-1",
        "Propylene Glycol", "Ziziphus Jujuba Fruit Extract",
        "Nelumbo Nucifera Flower Extract", "Pueraria Lobata Root Extract",
        "Natto Gum", "Glycyrrhiza Uralensis (Licorice) Root Extract",
        "Prunus Mume Fruit Extract", "Citronellol", "Citral", "Geraniol",
        "Hydrogenated Lecithin", "BHT", "Citric Acid",
        "Lentinus Edodes Extract", "Tocopherol", "Hydrolyzed Soybean Extract",
        "Paeonia Albiflora Root Extract",
        "Zingiber Officinale (Ginger) Root Extract",
    ]),
    ("The Face Shop", "Rice and Ceramide Moisturizing Cream", [
        "Water", "Glycerin", "Dipropylene Glycol", "Cyclopentasiloxane",
        "Caprylic/Capric Triglyceride", "Behenyl Alcohol", "Betaine",
        "Neopentyl Glycol Diheptanoate", "Tri-C14-15 Alkyl Citrate",
        "Stearic Acid", "1,2-Hexanediol", "Cetearyl Olivate",
        "Oryza Sativa (Rice) Extract", "Octyldodecyl Lactate",
        "Diisostearyl Malate", "Oryza Sativa (Rice) Bran Oil", "Ceramide NP",
        "Glycosphingolipids", "Butyrospermum Parkii (Shea) Butter",
        "Sorbitan Olivate", "PEG-100 Stearate", "Glyceryl Stearate",
        "Isoceteth-25", "Isoceteth-10",
        "Dimethicone/Vinyl Dimethicone Crosspolymer", "Polyacrylate-13",
        "Dimethicone", "Cyclomethicone", "Polyisobutene", "Polysorbate 20",
        "Sodium Hyaluronate", "Polyglyceryl-10 Oleate", "Lecithin",
        "Trisodium EDTA", "Caprylic/Capric Glycerides", "Ethylhexylglycerin",
        "Phenoxyethanol", "Parfum",
    ]),
    ("Nature Republic", "Soothing and Moisture Aloe Vera 92 Soothing Gel", [
        "Aloe Barbadensis Leaf Extract", "Alcohol", "Glyceryl Polyacrylate",
        "Dipropylene Glycol", "Butylene Glycol", "Glycerin",
        "Propylene Glycol", "1,2-Hexanediol", "Polyglutamic Acid", "Betaine",
        "Sodium Hyaluronate", "Calendula Officinalis Flower Extract",
        "Mentha Viridis Extract", "Melissa Officinalis Extract", "Carbomer",
        "PEG-60 Hydrogenated Castor Oil", "Triethanolamine", "Phenoxyethanol",
        "Water", "Fragrance", "Disodium EDTA",
    ]),
    ("I'm From", "Mugwort Essence", [
        "Artemisia Princeps Extract",
    ]),
    ("Round Lab", "1025 Dokdo Toner", [
        "Purified Water", "Butylene Glycol", "Glycerin", "Pentylene Glycol",
        "Propanediol", "Chondrus Crispus Extract",
        "Saccharum Officinarum Extract", "Sea Water", "1,2-Hexanediol",
        "Protease", "Betaine", "Panthenol", "Ethylhexylglycerin", "Allantoin",
        "Xanthan Gum", "Disodium EDTA",
    ]),
    ("Dr. Jart+", "Ceramidin Cream", [
        "Water", "Glycerin", "Dipropylene Glycol",
        "Caprylic/Capric Triglyceride", "Hydrogenated Poly(C6-14 Olefin)",
        "Hydrogenated Polydecene", "Cetearyl Alcohol", "1,2-Hexanediol",
        "Dimethicone", "Cyclomethicone", "Vegetable Oil",
        "Bifida Ferment Lysate", "Glyceryl Stearate SE", "Dimethiconol",
        "Cyclopentasiloxane", "Ulmus Davidiana Root Extract",
        "Amaranthus Caudatus Seed Extract",
        "Piper Methysticum Leaf/Root/Stem Extract",
        "Beta Vulgaris (Beet) Root Extract", "Algae Extract",
        "Artemisia Vulgaris Extract", "Portulaca Oleracea Extract",
        "Pueraria Thunbergiana Root Extract",
        "Glycyrrhiza Glabra (Licorice) Root Extract",
        "Paeonia Lactiflora Root Extract", "Cnidium Officinale Root Extract",
        "Hydrogenated Lecithin", "Sodium Hyaluronate",
        "Citrus Aurantium Bergamia (Bergamot) Fruit Oil", "Soluble Collagen",
        "Pelargonium Graveolens Flower Oil", "Aloe Barbadensis Leaf Juice",
        "Salvia Officinalis (Sage) Oil", "Pogostemon Cablin Oil",
        "Cetearyl Glucoside", "Cetearyl Olivate", "Sorbitan Olivate",
        "C12-16 Alcohols", "Ceramide 3", "Microcrystalline Cellulose",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Squalane", "Glyceryl Stearate", "PEG-100 Stearate",
        "Hydrolyzed Corn Starch", "Palmitic Acid", "Coco-Caprylate/Caprate",
        "Polysorbate 60", "Caramel", "Cellulose Gum", "Propylene Glycol",
        "Butylene Glycol", "Disodium EDTA", "Panthenol", "Acacia Senegal Gum",
        "Folic Acid", "Acetic Acid", "Cholesterol", "Raffinose",
        "Lactic Acid", "Xanthan Gum", "Tromethamine",
        "Palmitoyl Pentapeptide-4",
    ]),
    ("Torriden", "Dive In Low Molecular Hyaluronic Acid Serum", [
        "Water", "Butylene Glycol", "Glycerin", "Dipropylene Glycol",
        "1,2-Hexanediol", "Panthenol", "Sodium Hyaluronate",
        "Hydrolyzed Hyaluronic Acid", "Sodium Acetylated Hyaluronate",
        "Sodium Hyaluronate Crosspolymer", "Hydrolyzed Sodium Hyaluronate",
        "Allantoin", "Trehalose", "Betaine", "Propanediol",
        "Portulaca Oleracea Extract", "Hamamelis Virginiana Leaf Extract",
        "Madecassoside", "Madecassic Acid", "Ceramide NP", "Beta-Glucan",
        "Malachite Extract", "Cholesterol", "Pentylene Glycol",
        "Glyceryl Acrylate/Acrylic Acid Copolymer", "PVM/MA Copolymer",
        "Polyglyceryl-10 Laurate", "Xanthan Gum", "Tromethamine", "Carbomer",
        "Ethylhexylglycerin", "Scutellaria Baicalensis Root Extract",
        "Paeonia Suffruticosa Root Extract",
    ]),
    ("Numbuzin", "No. 3 Skin Softening Serum", [
        "Bifida Ferment Lysate", "Galactomyces Ferment Filtrate",
        "Butylene Glycol", "Methyl Gluceth-20", "Purified Water",
        "Niacinamide", "PEG-90", "1,2-Hexanediol", "Glycerin", "Squalane",
        "Alteromonas Ferment Extract", "Silk Extract", "Goat Milk Extract",
        "Sodium Hyaluronate", "Panthenol", "Adenosine", "Glycereth-26",
        "Xanthan Gum", "Polyglyceryl-3 Distearate", "Glyceryl Stearate SE",
        "Glyceryl Stearate Citrate",
        "Polyglyceryl-3 Methylglucose Distearate", "Carbomer", "Tromethamine",
        "Ethylhexylglycerin", "Caprylyl Glycol", "Tropolone", "Disodium EDTA",
    ]),
    ("Glamglow", "Supermud Clearing Treatment", [
        "Water", "Kaolin", "Magnesium Aluminum Silicate", "Sodium Hydroxide",
        "Eucalyptus Globulus", "Mandelic Acid", "Charcoal", "Benzyl Benzoate",
        "Linalool", "Glycolic Acid", "Lactic Acid", "Pyruvic Acid",
        "Salicylic Acid", "Xanthan Gum", "Aloe Barbadensis Leaf Juice",
        "Maltodextrin", "Iron Oxides", "Peppermint Oil", "Butylene Glycol",
        "Glycyrrhiza Glabra Root Extract", "Glycerin",
        "Chamomilla Recutita Flower Extract",
        "Calendula Officinalis Flower Extract",
        "Cucumis Sativus Fruit Extract", "Hedera Helix Extract",
        "Symphytum Officinale Leaf Extract", "Phenoxyethanol",
        "Ethylhexylglycerin", "Caprylyl Glycol", "Hexylene Glycol",
        "Potassium Sorbate", "Sodium Benzoate", "Tartaric Acid",
    ]),
    ("Aztec Secret", "Indian Healing Clay", [
        "Calcium Bentonite Clay",
    ]),
    ("Ole Henriksen", "Banana Bright Eye Creme", [
        "Water", "Simmondsia Chinensis (Jojoba) Seed Oil",
        "Butyrospermum Parkii (Shea) Butter", "Isododecane",
        "Coconut Alkanes", "Tetrahexyldecyl Ascorbate",
        "Polyglyceryl-3 Rice Branate", "Polyglyceryl-3 Beeswax",
        "Cetearyl Alcohol", "3-O-Ethyl Ascorbic Acid", "Glycerin",
        "Dilinoleic Acid/Propanediol Copolymer", "Polymethylsilsesquioxane",
        "Cocoyl Proline", "Pentaerythrityl Tetraisostearate",
        "Dimethicone Crosspolymer",
        "HDI/Trimethylol Hexyllactone Crosspolymer", "Polyacrylate-13",
        "Mica", "Polysorbate 20", "Caprylyl Glycol", "Titanium Dioxide",
        "Polyglyceryl-6 Ricinoleate", "Polyglyceryl-6 Caprylate",
        "Polyglyceryl-4 Caprate", "Polyglyceryl-3 Cocoate", "Phenoxyethanol",
        "Coco-Caprylate/Caprate", "Polyisobutene",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer", "Parfum",
        "Tamarindus Indica Seed Polysaccharide", "Tocopheryl Acetate",
        "Rosa Canina Fruit Extract",
    ]),
    ("Glow Recipe", "Watermelon Glow Pink Juice Moisturizer", [
        "Citrullus Lanatus (Watermelon) Fruit Extract",
        "Citrullus Lanatus (Watermelon) Fruit", "Hydrolyzed Wheat Protein",
        "Hydrolyzed Soy Protein", "Hydrolyzed Corn Protein", "Glutamic Acid",
        "Glycerin", "Cetearyl Olivate", "Sorbitan Olivate",
        "Sodium Hyaluronate", "Cetyl Alcohol",
        "Cyamopsis Tetragonoloba (Guar) Gum", "Xanthan Gum",
        "Apricot Kernel Amino Acids", "Alkanna Tinctoria Root Extract",
        "Scutellaria Baicalensis Root Extract",
        "Paeonia Suffruticosa (Peony) Root Extract",
        "Glycyrrhiza Glabra (Licorice) Root Extract", "Beta-Glucan",
        "Jasminum Grandiflorum (Jasmine) Flower Wax",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Brassica Oleracea Capitata (Cabbage) Leaf Extract",
        "Ipomoea Batatas (Sweet Potato) Root Extract", "Fragrance",
    ]),
    ("Glow Recipe", "Plum Plump Hyaluronic Serum", [
        "Aqua", "Glycerin", "Propanediol", "Pentylene Glycol",
        "Pleiogynium Timoriense Fruit Extract",
        "Podocarpus Elatus Fruit Extract",
        "Terminalia Ferdinandiana Fruit Extract",
        "Sodium Acetylated Hyaluronate", "Sodium Hyaluronate",
        "Tremella Fuciformis Polysaccharide", "Acacia Seyal Gum Extract",
        "sr-Spider Polypeptide-1", "Pantothenic Acid", "Phospholipids",
        "Sodium Hydroxide", "Spirulina Maxima Extract",
        "Raphanus Sativus (Radish) Root Extract", "Caprylyl Glycol",
        "Chlorphenesin", "Tetrasodium Glutamate Diacetate",
        "Polyglyceryl-6 Caprylate", "Polyglyceryl-4 Caprate",
        "Potassium Sorbate", "Propylene Glycol", "1,2-Hexanediol",
        "Citric Acid", "Ethylhexylglycerin", "Hydroxyacetophenone",
        "Carrageenan", "Chondrus Crispus", "Xanthan Gum", "Phenoxyethanol",
        "Fragrance",
    ]),
    ("Youth To The People", "Superfood Air-Whip Moisture Cream", [
        "Water", "Helianthus Annuus (Sunflower) Seed Oil",
        "Glyceryl Stearate", "Cetyl Alcohol", "Lecithin", "Glycerin",
        "Tocopheryl Acetate", "Ascorbic Acid", "Panthenol",
        "Sodium Hyaluronate Crosspolymer", "Butylene Glycol",
        "Brassica Oleracea Acephala (Kale) Leaf Extract",
        "Spinacia Oleracea (Spinach) Leaf Extract",
        "Camellia Sinensis (Green Tea) Leaf Extract",
        "Chamomilla Recutita (Matricaria) Flower Extract",
        "Medicago Sativa (Alfalfa) Extract",
        "Aloe Barbadensis (Aloe Vera) Leaf Extract", "Sodium Hyaluronate",
        "Fragrance", "Hydroxyethylcellulose", "Pentylene Glycol",
        "Ethylhexylglycerin", "Phenoxyethanol", "Potassium Sorbate",
        "Sodium Benzoate", "Chlorophyll",
    ]),
    ("Farmacy", "Honey Halo Ultra-Hydrating Ceramide Moisturizer", [
        "Water", "Glycerin", "Butyrospermum Parkii (Shea) Butter",
        "Vegetable Oil", "C13-15 Alkane", "Cetearyl Alcohol",
        "Pentaerythrityl Tetraisostearate", "1,2-Hexanediol",
        "Bis-Diglyceryl Polyacyladipate-1", "Diisostearyl Malate",
        "Xylitylglucoside", "Honey Extract", "Betaine", "Panthenol",
        "Phytosterols", "Ceramide NP", "Propolis Extract",
        "Royal Jelly Extract", "Tocopherol",
        "Ficus Carica (Fig) Fruit Extract", "Hippophae Rhamnoides Oil",
        "Glucose", "Bisabolol", "Xylitol", "Anhydroxylitol",
        "Cetearyl Glucoside", "Triolein",
        "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Arginine", "Flavor", "Hydroxyacetophenone", "Xanthan Gum",
        "Glyceryl Dioleate", "Sodium Dilauramidoglutamide Lysine",
        "Sodium Phytate", "Sorbitan Isostearate", "Citric Acid",
        "Potassium Sorbate", "Sodium Benzoate",
    ]),
    ("Origins", "GinZing Refreshing Eye Cream", [
        "Water", "Methyl Trimethicone", "Butylene Glycol", "PEG-100 Stearate",
        "Dimethicone", "Cetyl Ricinoleate", "Silica",
        "Olea Europaea (Olive) Fruit Oil", "Glycerin", "Behenyl Alcohol",
        "Cucumis Sativus (Cucumber) Fruit Extract",
        "Panax Ginseng (Ginseng) Root Extract",
        "Castanea Sativa (Chestnut) Seed Extract",
        "Camellia Sinensis (Green Tea) Leaf Extract",
        "Cordyceps Sinensis Extract", "Magnolia Officinalis Bark Extract",
        "Pyrus Malus (Apple) Fruit Extract",
        "Scutellaria Baicalensis Root Extract", "Pantethine", "Panthenol",
        "Caprylic/Capric Triglyceride", "Butyrospermum Parkii (Shea Butter)",
        "Caffeine", "Coleus Barbatus Extract", "Yeast Extract", "Folic Acid",
        "Hydrogenated Lecithin", "Jojoba Wax PEG-120 Esters", "Biotin",
        "Tribehenin", "Myristyl Alcohol", "Palmitoyl Tetrapeptide-7",
        "Trehalose", "Sodium Hyaluronate", "Ascorbyl Tocopheryl Maleate",
        "Hesperidin Methyl Chalcone", "Sodium Sulfite",
        "Sodium Metabisulfite", "Steareth-20", "Dipeptide-2",
        "Ethylhexylglycerin", "Carbomer", "Tromethamine", "Sorbic Acid",
        "Chlorphenesin", "Phenoxyethanol", "Mica", "Titanium Dioxide",
        "Iron Oxides",
    ]),
    ("Versed", "Dew Point Moisturizing Gel-Cream", [
        "Water", "Glycerin", "Propylene Glycol", "Squalane",
        "Aloe Barbadensis Leaf Juice", "Camellia Sinensis Leaf Extract",
        "Simmondsia Chinensis (Jojoba) Seed Oil", "1,2-Hexanediol",
        "Phenoxyethanol", "Carbomer", "Polyacrylamide",
        "Triticum Vulgare (Wheat) Germ Oil", "C13-14 Isoparaffin",
        "Sodium Hydroxide", "Sambucus Nigra Flower Extract", "Laureth-7",
        "Trisodium Ethylenediamine Disuccinate", "Sodium Hyaluronate",
        "Potassium Sorbate", "Sodium Benzoate", "Citric Acid",
    ]),
    ("Dr. Jart+", "Cicapair Tiger Grass Color Correcting Treatment", [
        "Aqua", "Cyclopentasiloxane", "Titanium Dioxide", "Dimethicone",
        "Caprylyl Methicone", "Ethylhexyl Palmitate", "Glycerin",
        "Lauryl PEG-8 Dimethicone", "Octyldodecanol", "Phenyl Trimethicone",
        "Triethylhexanoin", "Butylene Glycol", "Centella Asiatica Extract",
        "Niacinamide", "Tridecyl Trimellitate", "Trimethylsiloxysilicate",
        "Disteardimonium Hectorite", "1,2-Hexanediol",
        "Dimethicone/Vinyl Dimethicone Crosspolymer", "PEG-10 Dimethicone",
        "Phytosteryl/Isostearyl/Cetyl/Stearyl/Behenyl Dimer Dilinoleate",
        "Vinyl Dimethicone/Methicone Silsesquioxane Crosspolymer",
        "Iron Oxides", "Glyceryl Tribehenate/Isostearate/Eicosandioate",
        "Magnesium Sulfate", "Hydrogenated Coco-Glycerides", "Stearic Acid",
        "Alumina", "Panthenol", "Ceresin", "Ethylcellulose",
        "Caprylyl Glycol", "Synthetic Fluorphlogopite",
        "Chromium Oxide Greens", "Polyvinyl Alcohol", "Ethylhexylglycerin",
        "Madecassoside", "Adenosine", "Trisodium Ethylenediamine Disuccinate",
        "Triethoxycaprylylsilane",
        "Eryngium Maritimum Callus Culture Filtrate", "Glycine Soja Peptide",
        "Streptococcus Thermophilus Ferment", "Aluminium Hydroxide",
        "Asiaticoside", "Houttuynia Cordata Extract",
        "Ilex Aquifolium Leaf Extract", "Centella Asiatica Leaf Extract",
        "Achillea Millefolium Oil", "Hedera Helix Extract", "Tocopherol",
        "Silica", "Calcium Chloride", "Asiatic Acid", "Madecassic Acid",
    ]),
    ("The Ordinary", "Azelaic Acid Suspension 10%", [
        "Aqua", "Isodecyl Neopentanoate", "Dimethicone", "Azelaic Acid",
        "Dimethicone/Bis-Isobutyl PPG-20 Crosspolymer", "Dimethyl Isosorbide",
        "Hydroxyethyl Acrylate/Sodium Acryloyldimethyl Taurate Copolymer",
        "Polysilicone-11", "Isohexadecane", "Tocopherol",
        "Trisodium Ethylenediamine Disuccinate", "Isoceteth-20",
        "Polysorbate 60", "Triethanolamine", "Ethoxydiglycol",
        "Phenoxyethanol", "Chlorphenesin",
    ]),
    ("Supergoop!", "Glowscreen SPF 40", [
        "Avobenzone", "Homosalate", "Octisalate", "Octocrylene", "Water",
        "Propanediol", "Butyloctyl Salicylate", "Glycerin",
        "C12-15 Alkyl Benzoate", "Polymethylsilsesquioxane", "Niacinamide",
        "Glyceryl Stearate Citrate", "Bismuth Oxychloride", "Mica",
        "Titanium Dioxide", "Lauryl Lactate", "Isododecane",
        "Isodecyl Neopentanoate", "Glyceryl Stearate", "Diisopropyl Sebacate",
        "Cetyl Phosphate", "Caprylic/Capric Triglyceride", "Coco-Caprylate",
        "Ethylhexyl Hydroxystearate", "Butylene Glycol", "Arginine",
        "Hydroxyacetophenone", "Acrylates/C10-30 Alkyl Acrylate Crosspolymer",
        "Trisodium Ethylenediamine Disuccinate", "Phospholipids",
        "Limonium Gerberi Extract",
        "Leuconostoc/Radish Root Ferment Filtrate",
        "Theobroma Cacao (Cocoa) Seed Extract", "Pantothenic Acid",
        "Tocopherol", "Helianthus Annuus (Sunflower) Seed Oil",
        "Ferulic Acid",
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

    # Already-researched ingredients — auto-detected by reading each packet's
    # ingredient.inci_name field directly. More robust than inverting the
    # filename slug, which drops the distinction between comma-with-digits
    # (e.g. "1,2-Hexanediol") and hyphen-with-words (e.g. "Cetearyl Alcohol")
    # once both get collapsed into hyphens in the slug.
    done: set[str] = set()
    for f in RESEARCH_DIR.glob("*.json"):
        try:
            data = json.loads(f.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        inci = data.get("ingredient", {}).get("inci_name", "")
        if inci:
            done.add(inci.lower().strip())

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
