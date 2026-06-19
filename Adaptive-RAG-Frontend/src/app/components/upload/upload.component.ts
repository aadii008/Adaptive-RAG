import { Component, EventEmitter, inject, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RagApiService } from '../../services/rag-api.service';

@Component({
  selector: 'app-upload',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './upload.component.html',
  styleUrl: './upload.component.css',
})
export class UploadComponent {
  @Output() close = new EventEmitter<void>();

  private api = inject(RagApiService);

  selectedFile: File | null = null;
  description = '';

  uploading = signal(false);
  statusMessage = signal('');
  success = signal(true);

  onClose(): void {
    this.close.emit();
  }

  onOverlayClick(event: MouseEvent): void {
    if ((event.target as HTMLElement).classList.contains('overlay')) {
      this.onClose();
    }
  }

  onFile(e: Event) {
    const input = e.target as HTMLInputElement;
    this.selectedFile = input.files?.[0] ?? null;
    this.statusMessage.set('');
  }

  submit() {
    if (!this.selectedFile || !this.description.trim()) return;

    this.uploading.set(true);
    this.statusMessage.set('');

    this.api.uploadDocument(this.selectedFile, this.description).subscribe({
      next: (res) => {
        this.success.set(res.status);
        this.statusMessage.set(
          res.status
            ? `✅ Indexed "${this.selectedFile?.name}" successfully`
            : '❌ Upload failed'
        );
        this.uploading.set(false);
        if (res.status) {
          this.selectedFile = null;
          this.description = '';
          // Auto-close after 1.5s on success
          setTimeout(() => this.onClose(), 1500);
        }
      },
      error: (err) => {
        this.success.set(false);
        this.statusMessage.set(`❌ ${err.error?.detail ?? err.message}`);
        this.uploading.set(false);
      },
    });
  }
}