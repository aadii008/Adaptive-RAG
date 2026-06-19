import { Component, EventEmitter, inject, Output } from '@angular/core';
import { SessionService } from '../../services/session.service';

@Component({
  selector: 'app-header',
  standalone: true,
  templateUrl: './header.component.html',
  styleUrl: './header.component.css',
})
export class HeaderComponent {
  @Output() openUpload = new EventEmitter<void>();
  private session = inject(SessionService);

  shortId(): string {
    return this.session.sessionId().slice(0, 8);
  }

  onUpload(): void {
    this.openUpload.emit();
  }
}