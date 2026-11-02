/**
 * Zero-dependency docx → plain text for browser.
 * Parses OOXML zip via central directory + DecompressionStream (no npm zip lib).
 */

const ZIP_LOCAL_FILE_SIGNATURE = 0x04034b50;
const ZIP_CENTRAL_FILE_SIGNATURE = 0x02014b50;
const ZIP_END_CENTRAL_SIGNATURE = 0x06054b50;
const COMPRESSION_STORED = 0;
const COMPRESSION_DEFLATE = 8;

function readUint16LE(view: DataView, offset: number): number {
  return view.getUint16(offset, true);
}

function readUint32LE(view: DataView, offset: number): number {
  return view.getUint32(offset, true);
}

function findEndOfCentralDirectory(bytes: Uint8Array): number {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const maxComment = 0xffff;
  const start = Math.max(0, bytes.length - (22 + maxComment));
  for (let offset = bytes.length - 22; offset >= start; offset -= 1) {
    if (readUint32LE(view, offset) === ZIP_END_CENTRAL_SIGNATURE) {
      return offset;
    }
  }
  throw new Error("无效的 docx（找不到 zip 目录）");
}

async function inflateRaw(bytes: Uint8Array): Promise<Uint8Array> {
  if (typeof DecompressionStream === "undefined") {
    throw new Error("当前浏览器不支持解压 docx，请改用粘贴正文或升级浏览器");
  }
  const stream = new Blob([bytes as BlobPart])
    .stream()
    .pipeThrough(new DecompressionStream("deflate-raw"));
  const buffer = await new Response(stream).arrayBuffer();
  return new Uint8Array(buffer);
}

async function readZipEntry(
  bytes: Uint8Array,
  entryName: string,
): Promise<Uint8Array | null> {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const eocdOffset = findEndOfCentralDirectory(bytes);
  let centralOffset = readUint32LE(view, eocdOffset + 16);
  const centralTotal = readUint16LE(view, eocdOffset + 10);

  for (let index = 0; index < centralTotal; index += 1) {
    if (readUint32LE(view, centralOffset) !== ZIP_CENTRAL_FILE_SIGNATURE) {
      throw new Error("docx zip 中央目录损坏");
    }
    const compression = readUint16LE(view, centralOffset + 10);
    const compressedSize = readUint32LE(view, centralOffset + 20);
    const nameLength = readUint16LE(view, centralOffset + 28);
    const extraLength = readUint16LE(view, centralOffset + 30);
    const commentLength = readUint16LE(view, centralOffset + 32);
    const localHeaderOffset = readUint32LE(view, centralOffset + 42);
    const nameStart = centralOffset + 46;
    const nameEnd = nameStart + nameLength;
    const name = new TextDecoder("utf-8").decode(bytes.subarray(nameStart, nameEnd));
    centralOffset = nameEnd + extraLength + commentLength;

    if (name !== entryName) {
      continue;
    }
    if (readUint32LE(view, localHeaderOffset) !== ZIP_LOCAL_FILE_SIGNATURE) {
      throw new Error("docx zip 本地头损坏");
    }
    const localNameLength = readUint16LE(view, localHeaderOffset + 26);
    const localExtraLength = readUint16LE(view, localHeaderOffset + 28);
    const dataStart = localHeaderOffset + 30 + localNameLength + localExtraLength;
    const dataEnd = dataStart + compressedSize;
    if (dataEnd > bytes.length) {
      throw new Error("docx zip 数据损坏");
    }
    const payload = bytes.subarray(dataStart, dataEnd);
    if (compression === COMPRESSION_STORED) {
      return payload.slice();
    }
    if (compression === COMPRESSION_DEFLATE) {
      return inflateRaw(payload);
    }
    throw new Error(`不支持的 zip 压缩方式: ${compression}`);
  }
  return null;
}

function xmlToPlainText(documentXml: string): string {
  const parsed = new DOMParser().parseFromString(documentXml, "application/xml");
  const parseError = parsed.getElementsByTagName("parsererror")[0];
  if (parseError) {
    throw new Error("docx 内容解析失败");
  }
  const paragraphs = Array.from(parsed.getElementsByTagName("w:p")).map((paragraph) =>
    Array.from(paragraph.getElementsByTagName("w:t"))
      .map((node) => node.textContent || "")
      .join(""),
  );
  return paragraphs
    .map((line) => line.trimEnd())
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

export async function extractDocxPlainText(arrayBuffer: ArrayBuffer): Promise<string> {
  const bytes = new Uint8Array(arrayBuffer);
  const documentBytes = await readZipEntry(bytes, "word/document.xml");
  if (!documentBytes) {
    throw new Error("无效的 docx 文件（缺少 document.xml）");
  }
  const documentXml = new TextDecoder("utf-8").decode(documentBytes);
  return xmlToPlainText(documentXml);
}
