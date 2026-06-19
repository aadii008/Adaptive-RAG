import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import {
  ChatSession,
  QueryResponse,
  UploadResponse,
} from '../models/message.model';

@Injectable({ providedIn: 'root' })
export class RagApiService {
  private http = inject(HttpClient);
  private readonly BASE = 'http://localhost:8000';

  query(query: string, sessionId: string): Observable<QueryResponse> {
    return this.http.post<QueryResponse>(`${this.BASE}/rag/query`, {
      query,
      session_id: sessionId,
    });
  }

  uploadDocument(file: File, description: string): Observable<UploadResponse> {
    const form = new FormData();
    form.append('file', file);
    return this.http.post<UploadResponse>(
      `${this.BASE}/rag/documents/upload`,
      form,
      { headers: { 'X-Description': description } }
    );
  }

  getHistory(sessionId: string): Observable<{ messages: any[] }> {
    return this.http.get<{ messages: any[] }>(
      `${this.BASE}/rag/sessions/${sessionId}/history`
    );
  }

  listSessions(): Observable<{ sessions: ChatSession[] }> {
    return this.http.get<{ sessions: ChatSession[] }>(
      `${this.BASE}/rag/sessions`
    );
  }

  clearSession(sessionId: string): Observable<unknown> {
    return this.http.delete(`${this.BASE}/rag/sessions/${sessionId}`);
  }

  renameSession(sessionId: string, name: string): Observable<unknown> {
    return this.http.put(`${this.BASE}/rag/sessions/${sessionId}/name`, {
      name,
    });
  }
}