"""
Audio Converter UI - Application principale
Convertit des fichiers audio vers OPUS avec ffmpeg
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from pathlib import Path
import subprocess
import threading
from enum import Enum
from dataclasses import dataclass
from typing import Optional, List
import os


class QualityPreset(Enum):
    """Presets de qualité pour la conversion"""
    LOW = ("Basse (Mono Podcast)", "libopus", 48000, 1, 64000)
    STANDARD = ("Standard (192k VBR)", "libopus", 48000, 2, 192000)
    HIGH = ("Haute Qualité", "libopus", 48000, 2, 256000)
    
    def __init__(self, label, codec, sample_rate, channels, bitrate):
        self.label = label
        self.codec = codec
        self.sample_rate = sample_rate
        self.channels = channels
        self.bitrate = bitrate


@dataclass
class ConversionConfig:
    """Configuration pour la conversion"""
    preset: QualityPreset
    codec: str
    sample_rate: int
    channels: int
    bitrate: int
    source_types: List[str]
    min_bitrate: Optional[int] = None
    delete_originals: bool = False
    
    @classmethod
    def from_preset(cls, preset: QualityPreset):
        return cls(
            preset=preset,
            codec=preset.codec,
            sample_rate=preset.sample_rate,
            channels=preset.channels,
            bitrate=preset.bitrate,
            source_types=[],
            min_bitrate=None,
            delete_originals=False
        )


class AudioConverterModel:
    """Modèle - Logique métier de conversion"""
    
    SUPPORTED_FORMATS = {
        'mp3': 'MP3',
        'wav': 'WAV',
        'flac': 'FLAC',
        'aac': 'AAC/M4A',
        'm4a': 'AAC/M4A',
        'ogg': 'OGG',
        'wma': 'WMA',
        'aiff': 'AIFF'
    }
    
    def __init__(self):
        self.ffmpeg_available = self._check_ffmpeg()
    
    def _check_ffmpeg(self) -> bool:
        """Vérifie si ffmpeg est disponible"""
        try:
            subprocess.run(['ffmpeg', '-version'], 
                         capture_output=True, 
                         check=True,
                         creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def get_audio_files(self, path: Path, extensions: List[str]) -> List[Path]:
        """Récupère les fichiers audio du chemin spécifié"""
        files = []
        
        if path.is_file():
            if not extensions or path.suffix.lower().lstrip('.') in extensions:
                files.append(path)
        elif path.is_dir():
            for ext in (extensions or self.SUPPORTED_FORMATS.keys()):
                files.extend(path.rglob(f"*.{ext}"))
        
        return sorted(files)
    
    def should_convert_file(self, file_path: Path, config: ConversionConfig) -> tuple[bool, str]:
        """Détermine si un fichier doit être converti selon les critères"""
        if not config.min_bitrate:
            return True, "OK"
        
        try:
            # Obtenir le bitrate du fichier source
            cmd = [
                'ffprobe', '-v', 'error',
                '-select_streams', 'a:0',
                '-show_entries', 'stream=bit_rate',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                str(file_path)
            ]
            result = subprocess.run(cmd, capture_output=True, text=True,
                                  creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            
            if result.stdout.strip():
                bitrate = int(result.stdout.strip())
                if bitrate < config.min_bitrate:
                    return False, f"Bitrate trop bas: {bitrate/1000:.0f}k"
            
            return True, "OK"
        except Exception as e:
            return True, f"Impossible de vérifier: {str(e)}"
    
    def convert_file(self, input_path: Path, output_dir: Path, config: ConversionConfig, 
                    log_callback=None) -> tuple[bool, str, Optional[Path]]:
        """Convertit un fichier audio en OPUS"""
        try:
            # Créer le répertoire de sortie
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Nom du fichier de sortie
            output_path = output_dir / f"{input_path.stem}.opus"
            
            # Vérifier si le fichier existe déjà
            if output_path.exists():
                msg = f"Ignoré (existe): {input_path.name}"
                if log_callback:
                    log_callback(msg)
                return True, msg, None
            
            # Construire la commande ffmpeg
            cmd = [
                'ffmpeg', '-i', str(input_path),
                '-c:a', config.codec,
                '-b:a', str(config.bitrate),
                '-ar', str(config.sample_rate),
                '-ac', str(config.channels),
                '-vn',  # Pas de vidéo
                '-y',   # Écraser si existe
                str(output_path)
            ]
            
            if log_callback:
                log_callback(f"Conversion: {input_path.name} -> {output_path.name}")
            
            # Exécuter la conversion
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            if result.returncode == 0:
                msg = f"✓ Converti: {input_path.name}"
                if log_callback:
                    log_callback(msg)
                return True, msg, input_path
            else:
                msg = f"✗ Erreur: {input_path.name} - {result.stderr[:100]}"
                if log_callback:
                    log_callback(msg)
                return False, msg, None
                
        except Exception as e:
            msg = f"✗ Exception: {input_path.name} - {str(e)}"
            if log_callback:
                log_callback(msg)
            return False, msg, None


class AudioConverterView(ttk.Frame):
    """Vue - Interface utilisateur"""
    
    def __init__(self, parent, model: AudioConverterModel):
        super().__init__(parent)
        self.model = model
        self.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Crée tous les widgets de l'interface"""
        
        # Section: Sélection des fichiers source
        source_frame = ttk.LabelFrame(self, text="Source", padding=10)
        source_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Sélection fichier/dossier
        path_frame = ttk.Frame(source_frame)
        path_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.path_var = tk.StringVar()
        ttk.Entry(path_frame, textvariable=self.path_var, state='readonly').pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(path_frame, text="Fichier", command=self.on_select_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(path_frame, text="Dossier", command=self.on_select_folder).pack(side=tk.LEFT)
        
        # Types de fichiers source
        types_label = ttk.Label(source_frame, text="Types de fichiers à convertir:")
        types_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.type_vars = {}
        types_frame = ttk.Frame(source_frame)
        types_frame.pack(fill=tk.X)
        
        for i, (ext, label) in enumerate(self.model.SUPPORTED_FORMATS.items()):
            var = tk.BooleanVar(value=False)
            self.type_vars[ext] = var
            cb = ttk.Checkbutton(types_frame, text=label, variable=var)
            cb.grid(row=i//4, column=i%4, sticky=tk.W, padx=5, pady=2)
        
        # Sélectionner/Désélectionner tout
        select_frame = ttk.Frame(source_frame)
        select_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(select_frame, text="Tout sélectionner", 
                  command=self.on_select_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(select_frame, text="Tout désélectionner", 
                  command=self.on_deselect_all).pack(side=tk.LEFT)
        
        # Seuil bitrate minimum
        bitrate_frame = ttk.Frame(source_frame)
        bitrate_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(bitrate_frame, text="Bitrate minimum source (optionnel):").pack(side=tk.LEFT, padx=(0, 5))
        self.min_bitrate_var = tk.StringVar()
        ttk.Entry(bitrate_frame, textvariable=self.min_bitrate_var, width=10).pack(side=tk.LEFT)
        ttk.Label(bitrate_frame, text="kbps (laisser vide pour ignorer)").pack(side=tk.LEFT, padx=(5, 0))
        
        # Option de suppression des originaux
        delete_frame = ttk.Frame(source_frame)
        delete_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.delete_originals_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            delete_frame, 
            text="Supprimer les fichiers originaux après conversion réussie",
            variable=self.delete_originals_var
        ).pack(anchor=tk.W)
        
        # Section: Configuration de conversion
        config_frame = ttk.LabelFrame(self, text="Configuration de conversion", padding=10)
        config_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Presets
        preset_label = ttk.Label(config_frame, text="Preset de qualité:")
        preset_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.preset_var = tk.StringVar(value=QualityPreset.STANDARD.name)
        preset_frame = ttk.Frame(config_frame)
        preset_frame.pack(fill=tk.X, pady=(0, 10))
        
        for preset in QualityPreset:
            ttk.Radiobutton(
                preset_frame, 
                text=preset.label,
                variable=self.preset_var,
                value=preset.name,
                command=self.on_preset_changed
            ).pack(anchor=tk.W, padx=20)
        
        # Paramètres personnalisés
        custom_label = ttk.Label(config_frame, text="Paramètres personnalisés:")
        custom_label.pack(anchor=tk.W, pady=(10, 5))
        
        custom_frame = ttk.Frame(config_frame)
        custom_frame.pack(fill=tk.X)
        
        # Bitrate
        ttk.Label(custom_frame, text="Bitrate:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.bitrate_var = tk.StringVar(value=str(QualityPreset.STANDARD.bitrate))
        ttk.Entry(custom_frame, textvariable=self.bitrate_var, width=10).grid(row=0, column=1, sticky=tk.W)
        ttk.Label(custom_frame, text="bps").grid(row=0, column=2, sticky=tk.W, padx=(5, 20))
        
        # Sample rate
        ttk.Label(custom_frame, text="Sample Rate:").grid(row=0, column=3, sticky=tk.W, padx=(0, 5))
        self.sample_rate_var = tk.StringVar(value=str(QualityPreset.STANDARD.sample_rate))
        ttk.Entry(custom_frame, textvariable=self.sample_rate_var, width=10).grid(row=0, column=4, sticky=tk.W)
        ttk.Label(custom_frame, text="Hz").grid(row=0, column=5, sticky=tk.W, padx=(5, 0))
        
        # Canaux
        ttk.Label(custom_frame, text="Canaux:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.channels_var = tk.StringVar(value=str(QualityPreset.STANDARD.channels))
        channels_combo = ttk.Combobox(custom_frame, textvariable=self.channels_var, 
                                     values=['1', '2'], width=8, state='readonly')
        channels_combo.grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        # Bouton de conversion
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.convert_button = ttk.Button(
            button_frame, 
            text="Convertir", 
            command=self.on_convert,
            style='Accent.TButton'
        )
        self.convert_button.pack(fill=tk.X)
        
        # Console de logs
        log_frame = ttk.LabelFrame(self, text="Journal", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Barre de progression
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            log_frame, 
            variable=self.progress_var,
            mode='determinate'
        )
        self.progress_bar.pack(fill=tk.X, pady=(5, 0))
    
    def on_select_file(self):
        """Sélectionne un fichier"""
        filename = filedialog.askopenfilename(
            title="Sélectionner un fichier audio",
            filetypes=[
                ("Tous les audio", " ".join(f"*.{ext}" for ext in self.model.SUPPORTED_FORMATS.keys())),
                ("Tous les fichiers", "*.*")
            ]
        )
        if filename:
            self.path_var.set(filename)
    
    def on_select_folder(self):
        """Sélectionne un dossier"""
        folder = filedialog.askdirectory(title="Sélectionner un dossier")
        if folder:
            self.path_var.set(folder)
    
    def on_select_all(self):
        """Sélectionne tous les types"""
        for var in self.type_vars.values():
            var.set(True)
    
    def on_deselect_all(self):
        """Désélectionne tous les types"""
        for var in self.type_vars.values():
            var.set(False)
    
    def on_preset_changed(self):
        """Met à jour les paramètres selon le preset sélectionné"""
        preset = QualityPreset[self.preset_var.get()]
        self.bitrate_var.set(str(preset.bitrate))
        self.sample_rate_var.set(str(preset.sample_rate))
        self.channels_var.set(str(preset.channels))
    
    def log(self, message: str):
        """Ajoute un message au journal"""
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, message + '\n')
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')
    
    def get_config(self) -> Optional[ConversionConfig]:
        """Récupère la configuration de conversion"""
        try:
            preset = QualityPreset[self.preset_var.get()]
            min_bitrate = None
            
            if self.min_bitrate_var.get().strip():
                min_bitrate = int(self.min_bitrate_var.get()) * 1000
            
            config = ConversionConfig(
                preset=preset,
                codec=preset.codec,
                sample_rate=int(self.sample_rate_var.get()),
                channels=int(self.channels_var.get()),
                bitrate=int(self.bitrate_var.get()),
                source_types=[ext for ext, var in self.type_vars.items() if var.get()],
                min_bitrate=min_bitrate,
                delete_originals=self.delete_originals_var.get()
            )
            return config
        except ValueError as e:
            messagebox.showerror("Erreur", f"Configuration invalide: {str(e)}")
            return None
    
    def on_convert(self):
        """Lance la conversion"""
        # Validation
        if not self.path_var.get():
            messagebox.showwarning("Attention", "Veuillez sélectionner un fichier ou dossier source")
            return
        
        config = self.get_config()
        if not config:
            return
        
        if not config.source_types:
            messagebox.showwarning("Attention", "Veuillez sélectionner au moins un type de fichier")
            return
        
        # Lancer la conversion dans un thread
        self.convert_button.config(state='disabled')
        self.log_text.config(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state='disabled')
        self.progress_var.set(0)
        
        thread = threading.Thread(target=self._convert_thread, args=(config,), daemon=True)
        thread.start()
    
    def _convert_thread(self, config: ConversionConfig):
        """Thread de conversion"""
        try:
            source_path = Path(self.path_var.get())
            
            self.log(f"Recherche des fichiers dans: {source_path}")
            files = self.model.get_audio_files(source_path, config.source_types)
            
            if not files:
                self.log("Aucun fichier trouvé avec les critères spécifiés")
                self.convert_button.config(state='normal')
                return
            
            self.log(f"Trouvé {len(files)} fichier(s) à traiter")
            if config.delete_originals:
                self.log("⚠️  Mode suppression des originaux activé")
            self.log("Les fichiers OPUS seront créés dans le même dossier que les originaux\n")
            
            success_count = 0
            skip_count = 0
            error_count = 0
            deleted_count = 0
            
            for i, file in enumerate(files):
                # Vérifier le bitrate si nécessaire
                should_convert, reason = self.model.should_convert_file(file, config)
                if not should_convert:
                    self.log(f"Ignoré ({reason}): {file.name}")
                    skip_count += 1
                    self.progress_var.set((i + 1) / len(files) * 100)
                    continue
                
                # Convertir (le fichier sera créé dans le même dossier que l'original)
                output_dir = file.parent
                success, msg, original_file = self.model.convert_file(file, output_dir, config, self.log)
                
                if success:
                    success_count += 1
                    
                    # Supprimer l'original si demandé et si la conversion a réussi
                    if config.delete_originals and original_file and original_file.exists():
                        try:
                            original_file.unlink()
                            self.log(f"  🗑️  Supprimé: {original_file.name}")
                            deleted_count += 1
                        except Exception as e:
                            self.log(f"  ⚠️  Impossible de supprimer {original_file.name}: {str(e)}")
                else:
                    error_count += 1
                
                # Mettre à jour la progression
                self.progress_var.set((i + 1) / len(files) * 100)
            
            self.log(f"\n{'='*50}")
            self.log(f"Terminé!")
            self.log(f"Succès: {success_count}, Ignorés: {skip_count}, Erreurs: {error_count}")
            if config.delete_originals:
                self.log(f"Fichiers supprimés: {deleted_count}")
            
        except Exception as e:
            self.log(f"\nErreur critique: {str(e)}")
        finally:
            self.convert_button.config(state='normal')


class AudioConverterApp(tk.Tk):
    """Application principale"""
    
    def __init__(self):
        super().__init__()
        
        self.title("Audio Converter - OPUS")
        self.geometry("800x700")
        
        # Style
        style = ttk.Style()
        style.theme_use('vista' if os.name == 'nt' else 'clam')
        
        # Modèle
        self.model = AudioConverterModel()
        
        # Vérifier ffmpeg
        if not self.model.ffmpeg_available:
            messagebox.showerror(
                "Erreur",
                "ffmpeg n'est pas installé ou n'est pas dans le PATH.\n"
                "Veuillez installer ffmpeg pour utiliser cette application."
            )
            self.destroy()
            return
        
        # Vue
        self.view = AudioConverterView(self, self.model)


def main():
    """Point d'entrée de l'application"""
    app = AudioConverterApp()
    app.mainloop()


if __name__ == '__main__':
    main()
