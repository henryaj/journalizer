/**
 * IndexedDB storage for offline queue
 */

import { openDB, type IDBPDatabase } from "idb";

const DB_NAME = "journalizer";
const DB_VERSION = 1;
const STORE_NAME = "pending_uploads";

interface PendingUpload {
  id: string;
  images: string[];
  createdAt: Date;
  attempts: number;
  lastError?: string;
}

let db: IDBPDatabase | null = null;

async function getDB(): Promise<IDBPDatabase> {
  if (db) return db;

  db = await openDB(DB_NAME, DB_VERSION, {
    upgrade(database) {
      if (!database.objectStoreNames.contains(STORE_NAME)) {
        const store = database.createObjectStore(STORE_NAME, { keyPath: "id" });
        store.createIndex("createdAt", "createdAt");
      }
    },
  });

  return db;
}

/**
 * Generate a unique ID for pending uploads
 */
function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

/**
 * Add images to the offline queue
 */
export async function queueUpload(images: string[]): Promise<string> {
  const database = await getDB();
  const id = generateId();

  const upload: PendingUpload = {
    id,
    images,
    createdAt: new Date(),
    attempts: 0,
  };

  await database.put(STORE_NAME, upload);
  return id;
}

/**
 * Get all pending uploads
 */
export async function getPendingUploads(): Promise<PendingUpload[]> {
  const database = await getDB();
  return database.getAllFromIndex(STORE_NAME, "createdAt");
}

/**
 * Get a specific pending upload
 */
export async function getPendingUpload(id: string): Promise<PendingUpload | undefined> {
  const database = await getDB();
  return database.get(STORE_NAME, id);
}

/**
 * Update a pending upload (e.g., after a failed attempt)
 */
export async function updatePendingUpload(
  id: string,
  updates: Partial<Omit<PendingUpload, "id">>
): Promise<void> {
  const database = await getDB();
  const existing = await database.get(STORE_NAME, id);
  if (existing) {
    await database.put(STORE_NAME, { ...existing, ...updates });
  }
}

/**
 * Remove a pending upload (after successful upload)
 */
export async function removePendingUpload(id: string): Promise<void> {
  const database = await getDB();
  await database.delete(STORE_NAME, id);
}

/**
 * Get count of pending uploads
 */
export async function getPendingCount(): Promise<number> {
  const database = await getDB();
  return database.count(STORE_NAME);
}

/**
 * Clear all pending uploads
 */
export async function clearPendingUploads(): Promise<void> {
  const database = await getDB();
  await database.clear(STORE_NAME);
}
