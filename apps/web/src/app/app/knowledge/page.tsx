"use client";

import { useCallback, useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge } from "@/components/common/status-badge";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type {
  KnowledgeDocument,
  KnowledgeSpace,
  KnowledgeSpaceDetail,
  SearchHit,
} from "@/lib/api/types-domain";
import { hasPermission } from "@/lib/auth/permissions";
import { extractDocxPlainText } from "@/lib/knowledge/extract-docx-text";

const TEXT_FILE_TYPES = [".txt", ".md", ".markdown", ".csv", ".json", ".log"];
const DOCX_FILE_TYPES = [".docx"];
const UPLOAD_FILE_TYPES = [...TEXT_FILE_TYPES, ...DOCX_FILE_TYPES];
const DOCX_MIME =
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document";

async function extractTextFromUploadFile(file: File): Promise<string> {
  const lower = file.name.toLowerCase();
  if (DOCX_FILE_TYPES.some((ext) => lower.endsWith(ext))) {
    return extractDocxPlainText(await file.arrayBuffer());
  }
  return (await file.text()).trim();
}

export default function KnowledgePage() {
  const { user, loading, refresh, permissionKeys } = useAuthSession();
  const canWrite = hasPermission(permissionKeys, "knowledge", "write");

  const [spaces, setSpaces] = useState<KnowledgeSpace[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [query, setQuery] = useState("X100 售后政策");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [docName, setDocName] = useState("");
  const [docContent, setDocContent] = useState("");
  const [pickedFile, setPickedFile] = useState<File | null>(null);
  const [showCreateSpace, setShowCreateSpace] = useState(false);
  const [spaceName, setSpaceName] = useState("");
  const [spaceDescription, setSpaceDescription] = useState("");
  const [spaceVisibility, setSpaceVisibility] = useState("internal");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadSpaces = useCallback(async () => {
    const data = await apiClient.get<KnowledgeSpace[]>("/knowledge");
    setSpaces(data);
    setSelectedId((prev) => prev || data[0]?.id || null);
  }, []);

  const loadSpaceDetail = useCallback(async (spaceId: string) => {
    const detail = await apiClient.get<KnowledgeSpaceDetail>(`/knowledge/${spaceId}`);
    setDocuments(detail.documents || []);
  }, []);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    loadSpaces()
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user, loadSpaces]);

  useEffect(() => {
    if (!user || !selectedId) {
      setDocuments([]);
      return;
    }
    let cancelled = false;
    loadSpaceDetail(selectedId)
      .then(() => {
        if (!cancelled) setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user, selectedId, loadSpaceDetail]);

  async function runSearch() {
    if (!selectedId) return;
    setBusy(true);
    try {
      const data = await apiClient.post<SearchHit[]>(`/knowledge/${selectedId}/search`, {
        query,
        limit: 5,
        mode: "hybrid",
      });
      setHits(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "检索失败");
    } finally {
      setBusy(false);
    }
  }

  async function createSpace() {
    if (!canWrite) return;
    const name = spaceName.trim();
    if (!name) {
      setError("请填写知识空间名称");
      return;
    }
    setBusy(true);
    try {
      const created = await apiClient.post<KnowledgeSpace>("/knowledge", {
        name,
        description: spaceDescription.trim() || null,
        visibility: spaceVisibility,
      });
      setSpaceName("");
      setSpaceDescription("");
      setSpaceVisibility("internal");
      setShowCreateSpace(false);
      setMessage(`已创建知识空间「${created.name}」`);
      setError(null);
      setHits([]);
      await loadSpaces();
      setSelectedId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建知识空间失败");
    } finally {
      setBusy(false);
    }
  }

  async function uploadDocument() {
    if (!selectedId || !canWrite) return;
    const name = docName.trim();
    if (!name) {
      setError("请填写文档名称");
      return;
    }
    setBusy(true);
    try {
      let content = docContent.trim();
      if (!content && pickedFile) {
        content = await extractTextFromUploadFile(pickedFile);
        setDocContent(content);
      }
      if (!content) {
        setError("请选择本地文件，或粘贴正文内容");
        setBusy(false);
        return;
      }
      const mimeType = pickedFile?.name.toLowerCase().endsWith(".docx")
        ? DOCX_MIME
        : "text/plain";
      await apiClient.post(`/knowledge/${selectedId}/documents`, {
        name,
        content,
        source_type: pickedFile ? "upload" : "manual",
        mime_type: mimeType,
      });
      setDocName("");
      setDocContent("");
      setPickedFile(null);
      setMessage(`已入库「${name}」，可立即混合检索验证 RAG`);
      setError(null);
      await Promise.all([loadSpaces(), loadSpaceDetail(selectedId)]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    } finally {
      setBusy(false);
    }
  }

  async function reindexSpace() {
    if (!selectedId || !canWrite) return;
    setBusy(true);
    try {
      const result = await apiClient.post<{ reindexed: number }>(
        `/knowledge/${selectedId}/reindex`,
      );
      setMessage(`已重建索引：${result.reindexed} 篇文档`);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "重建索引失败");
    } finally {
      setBusy(false);
    }
  }

  async function onPickFile(file: File | null) {
    if (!file) return;
    const lower = file.name.toLowerCase();
    const allowed = UPLOAD_FILE_TYPES.some((ext) => lower.endsWith(ext));
    if (!allowed) {
      setError(`暂仅支持：${UPLOAD_FILE_TYPES.join(" / ")}`);
      return;
    }
    setPickedFile(file);
    if (!docName.trim()) {
      setDocName(file.name.replace(/\.[^.]+$/, "") || file.name);
    }
    setBusy(true);
    setMessage(`正在读取「${file.name}」…`);
    try {
      const text = await extractTextFromUploadFile(file);
      if (!text) {
        setDocContent("");
        setError("未能从文件中提取正文，请检查文件或改为粘贴文本");
        setMessage(null);
        return;
      }
      setDocContent(text);
      setError(null);
      setMessage(`已从「${file.name}」提取正文（${text.length} 字），可直接点入库`);
    } catch (err) {
      setDocContent("");
      setError(err instanceof Error ? err.message : "读取本地文件失败");
      setMessage(null);
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">企业知识</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  const selectedSpace = spaces.find((item) => item.id === selectedId) ?? null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">企业知识</h1>
        <p className="mt-1 text-sm text-muted">
          选择知识空间后可入库文档并混合检索；完整问答请走知识 Agent。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {message ? <p className="text-sm text-muted">{message}</p> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {spaces.map((space) => (
          <button
            key={space.id}
            type="button"
            className={`border p-4 text-left ${
              selectedId === space.id ? "border-ink bg-panel" : "border-line bg-panel"
            }`}
            onClick={() => {
              setSelectedId(space.id);
              setHits([]);
              setMessage(null);
              setShowCreateSpace(false);
            }}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="font-semibold text-ink">{space.name}</div>
              <StatusBadge status={space.visibility} />
            </div>
            <p className="mt-2 text-sm text-muted">{space.description || "无描述"}</p>
            <div className="mt-3 text-xs text-muted">文档 {space.document_count}</div>
          </button>
        ))}
        {canWrite ? (
          <button
            type="button"
            className={`border border-dashed p-4 text-left ${
              showCreateSpace ? "border-ink bg-panel" : "border-line bg-panel hover:border-ink/50"
            }`}
            onClick={() => {
              setShowCreateSpace(true);
              setMessage(null);
              setError(null);
            }}
          >
            <div className="font-semibold text-ink">+ 新建知识空间</div>
            <p className="mt-2 text-sm text-muted">创建独立知识库，再上传文档做检索</p>
          </button>
        ) : null}
      </div>

      {canWrite && showCreateSpace ? (
        <section className="border border-line bg-panel p-4">
          <h2 className="font-medium text-ink">新建知识空间</h2>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">名称</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={spaceName}
                onChange={(event) => setSpaceName(event.target.value)}
                placeholder="例如：销售话术知识库"
              />
            </label>
            <label className="block text-sm md:col-span-2">
              <span className="text-xs text-muted">描述（可选）</span>
              <input
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={spaceDescription}
                onChange={(event) => setSpaceDescription(event.target.value)}
                placeholder="用途说明"
              />
            </label>
            <label className="block text-sm">
              <span className="text-xs text-muted">可见性</span>
              <select
                className="mt-1 w-full border border-line bg-white px-3 py-2"
                value={spaceVisibility}
                onChange={(event) => setSpaceVisibility(event.target.value)}
              >
                <option value="internal">internal（内部）</option>
                <option value="private">private（私有）</option>
                <option value="public">public（公开）</option>
              </select>
            </label>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              className="border border-ink bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
              disabled={busy}
              onClick={() => void createSpace()}
            >
              创建
            </button>
            <button
              type="button"
              className="border border-line px-4 py-2 text-sm disabled:opacity-60"
              disabled={busy}
              onClick={() => {
                setShowCreateSpace(false);
                setSpaceName("");
                setSpaceDescription("");
                setSpaceVisibility("internal");
              }}
            >
              取消
            </button>
          </div>
        </section>
      ) : null}

      {selectedSpace ? (
        <div className="grid gap-4 xl:grid-cols-2">
          <section className="border border-line bg-panel p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-medium text-ink">文档列表 · {selectedSpace.name}</h2>
              {canWrite ? (
                <button
                  type="button"
                  className="border border-line px-3 py-1.5 text-xs disabled:opacity-60"
                  disabled={busy || !selectedId}
                  onClick={() => void reindexSpace()}
                >
                  重建索引
                </button>
              ) : null}
            </div>
            <div className="mt-3 space-y-2">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="flex flex-wrap items-center justify-between gap-2 border border-line px-3 py-2 text-sm"
                >
                  <div>
                    <div className="font-medium text-ink">{doc.name}</div>
                    <div className="mt-0.5 text-xs text-muted">
                      {doc.source_type || "manual"}
                      {doc.size_bytes != null ? ` · ${doc.size_bytes} bytes` : ""}
                    </div>
                  </div>
                  <StatusBadge status={doc.status} />
                </div>
              ))}
              {!documents.length ? (
                <p className="text-sm text-muted">该空间暂无文档，可在右侧上传入库。</p>
              ) : null}
            </div>
          </section>

          <section className="border border-line bg-panel p-4">
            <h2 className="font-medium text-ink">上传 / 入库</h2>
            <p className="mt-1 text-xs text-muted">
              配置 SILICONFLOW_API_KEY 后使用真实向量；更换模型或新填密钥后请点「重建索引」。
            </p>
            {!canWrite ? (
              <p className="mt-2 text-sm text-muted">当前账号无 knowledge:write，仅可检索。</p>
            ) : (
              <div className="mt-3 space-y-3 text-sm">
                <label className="block">
                  <span className="text-xs text-muted">文档名称</span>
                  <input
                    className="mt-1 w-full border border-line bg-white px-3 py-2"
                    value={docName}
                    onChange={(event) => setDocName(event.target.value)}
                    placeholder="例如：X100 售后政策补充"
                  />
                </label>
                <label className="block">
                  <span className="text-xs text-muted">
                    本地文件（{UPLOAD_FILE_TYPES.join(" / ")}）
                  </span>
                  <input
                    type="file"
                    accept={[...UPLOAD_FILE_TYPES, DOCX_MIME].join(",")}
                    className="mt-1 block w-full text-xs"
                    disabled={busy}
                    onChange={(event) => void onPickFile(event.target.files?.[0] ?? null)}
                  />
                  {pickedFile ? (
                    <p className="mt-1 text-xs text-muted">
                      已选：{pickedFile.name}
                      {docContent.trim()
                        ? ` · 已提取 ${docContent.trim().length} 字，无需再手填正文`
                        : " · 等待提取正文"}
                    </p>
                  ) : null}
                </label>
                <label className="block">
                  <span className="text-xs text-muted">
                    正文预览（选文件后自动填充，可编辑；也可不选文件直接粘贴）
                  </span>
                  <textarea
                    className="mt-1 h-48 w-full border border-line bg-white px-3 py-2 font-mono text-xs"
                    value={docContent}
                    onChange={(event) => setDocContent(event.target.value)}
                    placeholder="选择上方文件后自动填入；或在此粘贴正文…"
                    spellCheck={false}
                  />
                </label>
                <button
                  type="button"
                  className="border border-ink bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
                  disabled={busy || !selectedId}
                  onClick={() => void uploadDocument()}
                >
                  入库并切分索引
                </button>
              </div>
            )}
          </section>
        </div>
      ) : null}

      <div className="border border-line bg-panel p-4">
        <h2 className="mb-3 font-medium text-ink">混合检索（RAG · Retrieval）</h2>
        <div className="flex flex-col gap-3 md:flex-row">
          <input
            className="flex-1 border border-line bg-white px-3 py-2 text-sm"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="输入检索问题，例如：X100 售后政策是什么？"
          />
          <button
            type="button"
            className="border border-line bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
            disabled={busy || !selectedId}
            onClick={() => void runSearch()}
          >
            混合检索
          </button>
        </div>
        <div className="mt-4 space-y-3">
          {hits.map((hit) => (
            <div key={hit.chunk_id} className="border border-line p-3">
              <div className="flex flex-wrap gap-3 text-xs text-muted">
                <span>{hit.document_name}</span>
                <span>
                  {hit.method} · score {hit.score}
                </span>
              </div>
              <p className="mt-2 whitespace-pre-wrap text-sm text-ink">{hit.content}</p>
            </div>
          ))}
          {!hits.length ? (
            <p className="text-sm text-muted">暂无检索结果，入库后点击「混合检索」验证。</p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
