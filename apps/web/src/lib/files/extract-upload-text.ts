import { extractDocxPlainText } from "@/lib/knowledge/extract-docx-text";

export const MEETING_UPLOAD_ACCEPT = ".txt,.md,.markdown,.docx";

const TEXT_EXTS = [".txt", ".md", ".markdown", ".csv", ".json", ".log"];
const DOCX_EXTS = [".docx"];

export async function extractTextFromUploadFile(file: File): Promise<string> {
  const lower = file.name.toLowerCase();
  if (DOCX_EXTS.some((ext) => lower.endsWith(ext))) {
    return extractDocxPlainText(await file.arrayBuffer());
  }
  if (!TEXT_EXTS.some((ext) => lower.endsWith(ext)) && !lower.endsWith(".docx")) {
    // Allow unknown text-like files via UTF-8 read; reject obvious binaries by empty result later.
  }
  const text = (await file.text()).trim();
  if (!text) {
    throw new Error("文件内容为空或无法按文本读取");
  }
  return text;
}

export function isSupportedMeetingUpload(file: File): boolean {
  const lower = file.name.toLowerCase();
  return [...TEXT_EXTS, ...DOCX_EXTS].some((ext) => lower.endsWith(ext));
}
