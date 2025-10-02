# Audio Converter - OPUS

Application de conversion audio avec interface graphique Tkinter pour ffmpeg.

## Fonctionnalités

- **Conversion par fichier ou par dossier** : Sélectionnez un seul fichier ou tout un dossier
- **Filtrage par type de fichier** : Choisissez quels formats source convertir (MP3, WAV, FLAC, AAC, OGG, etc.)
- **Seuil de bitrate** : Définissez un bitrate minimum pour filtrer les fichiers source
- **Presets de qualité** :
  - Basse qualité (Mono Podcast) : 64 kbps, mono, 48 kHz
  - Standard (192k VBR) : 192 kbps, stéréo, 48 kHz
  - Haute qualité : 256 kbps, stéréo, 48 kHz
- **Configuration personnalisée** : Ajustez manuellement le bitrate, sample rate et nombre de canaux
- **Format de sortie** : OPUS uniquement (codec optimal pour l'audio)
- **Journal de conversion** : Suivez la progression en temps réel
- **Barre de progression** : Visualisez l'avancement global

## Prérequis

- Python 3.7+ (avec tkinter)
- ffmpeg installé et accessible dans le PATH

### Installation de ffmpeg sous Windows

1. Téléchargez ffmpeg depuis https://ffmpeg.org/download.html
2. Extrayez l'archive
3. Ajoutez le dossier `bin` au PATH système

Ou via chocolatey :
```powershell
choco install ffmpeg
```

## Installation

Aucune dépendance Python externe n'est requise. L'application utilise uniquement des modules standard.

## Utilisation

Lancez l'application :
```powershell
python app.py
```

### Étapes de conversion

1. **Sélectionner la source** : Cliquez sur "Fichier" ou "Dossier" pour choisir ce que vous voulez convertir
2. **Choisir les types** : Cochez les formats de fichiers à inclure dans la conversion
3. **Optionnel - Seuil bitrate** : Définissez un bitrate minimum si vous souhaitez ignorer les fichiers de faible qualité
4. **Choisir un preset** : Sélectionnez un preset de qualité ou personnalisez les paramètres
5. **Sélectionner la sortie** : Choisissez où sauvegarder les fichiers convertis (par défaut : dossier "converted" dans le répertoire source)
6. **Convertir** : Cliquez sur "Convertir" et suivez la progression dans le journal

## Architecture

L'application suit le pattern **MVVM** (Model-View-ViewModel) :

- **Model** (`AudioConverterModel`) : Logique métier, interaction avec ffmpeg
- **View** (`AudioConverterView`) : Interface utilisateur Tkinter
- **ViewModel** : Intégré dans la vue pour la simplicité (KISS)

Principes appliqués :
- **KISS** (Keep It Simple, Stupid) : Code simple et direct
- **YAGNI** (You Aren't Gonna Need It) : Uniquement les fonctionnalités nécessaires
- **MVVM** : Séparation claire entre logique et présentation

## Formats supportés en entrée

- MP3
- WAV
- FLAC
- AAC/M4A
- OGG
- WMA
- AIFF

## Format de sortie

- OPUS uniquement (codec audio optimal pour qualité/taille)

## Licence

Libre d'utilisation
