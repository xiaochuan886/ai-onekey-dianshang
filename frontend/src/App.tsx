import { useState, useEffect, useCallback } from "react";
import {
  Plus, Trash2, ChevronDown, ChevronRight, RefreshCw, Upload, Sparkles,
  Video, Image as ImageIcon, Layers, BookOpen, Share2, CheckCircle2, XCircle,
  Loader2, Clock, Package, AlertCircle, Download, X, Maximize2,
  Send, UserCircle, Link2, type LucideIcon,
} from "lucide-react";
import {
  api, type Campaign, type Task, type QueueStats, type PlatformAccount,
  type PublishRecord, TASK_TYPES, type IconName,
} from "./api";

// ── Icon resolver ──
const ICONS: Record<IconName, LucideIcon> = {
  video: Video,
  image: ImageIcon,
  layers: Layers,
  "book-open": BookOpen,
  "share-2": Share2,
};

// ── Status config ──
const STATUS_CONFIG: Record<string, { label: string; cls: string; icon?: LucideIcon }> = {
  draft:                    { label: "草稿",       cls: "bg-slate-100 text-slate-600" },
  queued:                   { label: "排队中",     cls: "bg-blue-50 text-blue-600", icon: Clock },
  processing:               { label: "处理中",     cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  image_optimizing:         { label: "优化图片",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  scripting:                { label: "生成脚本",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  storyboard_generating:    { label: "生成分镜",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  video_generating:         { label: "生成视频",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  image_generating:         { label: "生成图片",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  copy_writing:             { label: "生成文案",   cls: "bg-amber-50 text-amber-600", icon: Loader2 },
  ready:                    { label: "完成",       cls: "bg-emerald-50 text-emerald-600", icon: CheckCircle2 },
  failed:                   { label: "失败",       cls: "bg-red-50 text-red-600", icon: XCircle },
};

function Badge({ status }: { status: string }) {
  const cfg = STATUS_CONFIG[status] || { label: status, cls: "bg-slate-100 text-slate-600" };
  const Icon = cfg.icon;
  const spin = Icon === Loader2;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium ${cfg.cls}`}>
      {Icon && <Icon className={`w-3 h-3 ${spin ? "animate-spin" : ""}`} />}
      {cfg.label}
    </span>
  );
}

function ProgressBar({ pct }: { pct: number }) {
  return (
    <div className="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
      <div className="h-full bg-gradient-to-r from-brand-500 to-brand-400 rounded-full transition-all duration-500 ease-out"
        style={{ width: `${pct}%` }} />
    </div>
  );
}

// ── Empty state ──
function EmptyState({ icon: Icon, title, hint }: { icon: LucideIcon; title: string; hint: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center animate-fade-in">
      <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mb-4">
        <Icon className="w-8 h-8 text-slate-400" />
      </div>
      <p className="text-sm font-medium text-slate-600 mb-1">{title}</p>
      <p className="text-xs text-slate-400">{hint}</p>
    </div>
  );
}

// ── Image preview modal ──
function PreviewModal({ url, label, onClose }: { url: string; label: string; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm animate-fade-in"
      onClick={onClose}>
      <div className="relative max-w-[90vw] max-h-[90vh]" onClick={(e) => e.stopPropagation()}>
        <img src={url} alt={label}
          className="max-w-full max-h-[90vh] rounded-xl shadow-2xl object-contain" />
        <div className="absolute top-0 inset-x-0 flex items-center justify-between p-3 bg-gradient-to-b from-black/60 to-transparent rounded-t-xl">
          <span className="text-sm text-white font-medium">{label}</span>
          <div className="flex items-center gap-2">
            <a href={url} download={label}
              className="p-2 rounded-lg bg-white/10 hover:bg-white/20 text-white transition-colors backdrop-blur-sm">
              <Download className="w-4 h-4" />
            </a>
            <button onClick={onClose}
              className="p-2 rounded-lg bg-white/10 hover:bg-white/20 text-white transition-colors backdrop-blur-sm">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Publish panel (shown when task is ready) ──
const PLATFORM_LABELS: Record<string, string> = {
  douyin: "抖音",
  xiaohongshu: "小红书",
  tencent: "视频号",
  taobao: "淘宝",
};

const PLATFORM_ICONS: Record<string, LucideIcon> = {
  douyin: Video,
  xiaohongshu: BookOpen,
  tencent: Share2,
  taobao: Package,
};

// Task type → publishable platforms
const TASK_PUBLISH_MAP: Record<string, string[]> = {
  video: ["douyin", "tencent", "taobao"],
  xhs_image: ["xiaohongshu", "douyin"],
  poster: [],
  whitebg: [],
  detail_page: [],
};

function PublishPanel({ task, onUpdate }: { task: Task; onUpdate: () => void }) {
  const [accounts, setAccounts] = useState<PlatformAccount[]>([]);
  const [records, setRecords] = useState<PublishRecord[]>([]);
  const [publishing, setPublishing] = useState<string | null>(null);

  const platforms = TASK_PUBLISH_MAP[task.task_type] || [];

  const refresh = useCallback(async () => {
    try {
      const [accs, recs] = await Promise.all([
        api.listAccounts(),
        api.getPublishRecords(task.id),
      ]);
      setAccounts(accs);
      setRecords(recs);
    } catch { /* ignore */ }
  }, [task.id]);

  useEffect(() => { refresh(); }, [refresh]);

  const handlePublish = async (platform: string) => {
    // Find a logged-in account for this platform
    const account = accounts.find((a) => a.platform === platform && a.logged_in);
    if (!account) {
      alert(`请先在「账号管理」中绑定并登录${PLATFORM_LABELS[platform]}账号`);
      return;
    }
    setPublishing(platform);
    try {
      await api.publishTask(task.id, platform, account.id);
      await refresh();
      onUpdate();
    } catch (e) {
      alert(`发布失败: ${e}`);
    }
    setPublishing(null);
  };

  if (platforms.length === 0) return null;

  return (
    <div className="space-y-2 mt-2 pt-2 border-t border-slate-100">
      <div className="flex items-center gap-2">
        <Send className="w-3.5 h-3.5 text-slate-400" />
        <span className="text-xs font-medium text-slate-500">发布到平台</span>
      </div>
      <div className="flex items-center gap-2 flex-wrap">
        {platforms.map((p) => {
          const Icon = PLATFORM_ICONS[p] || Package;
          const account = accounts.find((a) => a.platform === p && a.logged_in);
          const rec = records.find((r) => r.platform === p);
          const isPublishing = publishing === p;
          const isPublished = rec?.status === "published";
          const isFailed = rec?.status === "failed";

          return (
            <button
              key={p}
              onClick={() => handlePublish(p)}
              disabled={isPublishing || !account}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all active:scale-95
                ${isPublished
                  ? "bg-emerald-50 text-emerald-600 border border-emerald-200"
                  : isFailed
                  ? "bg-red-50 text-red-600 border border-red-200"
                  : account
                  ? "bg-white text-slate-600 border border-slate-200 hover:border-brand-300 hover:text-brand-600"
                  : "bg-slate-50 text-slate-300 border border-slate-100 cursor-not-allowed"
                }`}
            >
              {isPublishing ? <Loader2 className="w-3 h-3 animate-spin" /> :
               isPublished ? <CheckCircle2 className="w-3 h-3" /> :
               isFailed ? <XCircle className="w-3 h-3" /> :
               <Icon className="w-3 h-3" />}
              {PLATFORM_LABELS[p] || p}
              {!account && !isPublished && <span className="text-[10px] opacity-60">未绑定</span>}
              {rec?.published_url && (
                <a href={rec.published_url} target="_blank" rel="noopener noreferrer"
                  onClick={(e) => e.stopPropagation()}
                  className="ml-1 text-blue-500 hover:underline">
                  <Link2 className="w-3 h-3" />
                </a>
              )}
            </button>
          );
        })}
      </div>
      {/* Records */}
      {records.length > 0 && (
        <div className="space-y-1 mt-1">
          {records.slice(-3).reverse().map((r) => (
            <div key={r.id} className="flex items-center gap-2 text-[10px] text-slate-400">
              <span className={`w-1.5 h-1.5 rounded-full ${r.status === "published" ? "bg-emerald-500" : r.status === "failed" ? "bg-red-500" : "bg-amber-500"}`} />
              {PLATFORM_LABELS[r.platform] || r.platform} · {r.status === "published" ? "已发布" : r.status === "failed" ? "失败" : r.status}
              {r.message && <span className="truncate">· {r.message.slice(0, 50)}</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Account manager modal ──
function AccountModal({ onClose, onUpdate }: { onClose: () => void; onUpdate: () => void }) {
  const [accounts, setAccounts] = useState<PlatformAccount[]>([]);
  const [loading, setLoading] = useState<string | null>(null);
  const platforms = [
    { id: "douyin", label: "抖音" },
    { id: "xiaohongshu", label: "小红书" },
    { id: "tencent", label: "视频号" },
    { id: "taobao", label: "淘宝" },
  ];

  const refresh = useCallback(async () => {
    try { setAccounts(await api.listAccounts()); } catch { /* ignore */ }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const handleAdd = async (platform: string) => {
    setLoading(`add-${platform}`);
    try {
      await api.createAccount(platform);
      await refresh();
      onUpdate();
    } catch (e) { alert(`添加失败: ${e}`); }
    setLoading(null);
  };

  const handleLogin = async (id: number, platform: string) => {
    if (!confirm(`即将弹出浏览器窗口，请在窗口中扫码登录${PLATFORM_LABELS[platform]}。\n\n登录完成后浏览器会自动关闭。\n\n注意：请勿关闭此弹窗所在的浏览器标签页。`)) return;
    setLoading(`login-${id}`);
    try {
      const result = await api.loginAccount(id);
      if (result.status === "success") {
        await refresh();
      } else {
        alert(`登录失败: ${result.message}`);
      }
    } catch (e) { alert(`登录失败: ${e}`); }
    setLoading(null);
  };

  const handleDelete = async (id: number) => {
    if (!confirm("删除此账号及其登录态？")) return;
    await api.deleteAccount(id);
    await refresh();
    onUpdate();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-fade-in"
      onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[80vh] overflow-auto"
        onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <UserCircle className="w-5 h-5 text-brand-600" />
            <h3 className="text-sm font-semibold text-slate-800">平台账号管理</h3>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Add platforms */}
        <div className="p-5 space-y-4">
          <div>
            <p className="text-xs font-medium text-slate-500 mb-2">添加平台账号</p>
            <div className="flex items-center gap-2 flex-wrap">
              {platforms.map((p) => {
                const Icon = PLATFORM_ICONS[p.id] || Package;
                const exists = accounts.some((a) => a.platform === p.id);
                return (
                  <button key={p.id} onClick={() => handleAdd(p.id)} disabled={exists || loading === `add-${p.id}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-slate-200 hover:border-brand-300 hover:text-brand-600 disabled:opacity-40 disabled:cursor-not-allowed transition-all">
                    {loading === `add-${p.id}` ? <Loader2 className="w-3 h-3 animate-spin" /> : <Icon className="w-3 h-3" />}
                    {p.label}
                    {exists && <CheckCircle2 className="w-3 h-3 text-emerald-500" />}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Existing accounts */}
          <div className="space-y-2">
            <p className="text-xs font-medium text-slate-500">已绑定账号</p>
            {accounts.length === 0 ? (
              <p className="text-xs text-slate-400 py-4 text-center">暂无账号，请先添加</p>
            ) : (
              accounts.map((a) => {
                const Icon = PLATFORM_ICONS[a.platform] || Package;
                return (
                  <div key={a.id} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg border border-slate-100">
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${a.logged_in ? "bg-emerald-50" : "bg-slate-100"}`}>
                      <Icon className={`w-4 h-4 ${a.logged_in ? "text-emerald-600" : "text-slate-400"}`} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-slate-700">{PLATFORM_LABELS[a.platform] || a.platform}</p>
                      <p className="text-[10px] text-slate-400">
                        {a.logged_in ? "✅ 已登录" : "❌ 未登录"}
                        {a.last_used_at && ` · 最后使用 ${new Date(a.last_used_at).toLocaleDateString()}`}
                      </p>
                    </div>
                    <div className="flex items-center gap-1">
                      {!a.logged_in && (
                        <button onClick={() => handleLogin(a.id, a.platform)}
                          disabled={loading === `login-${a.id}`}
                          className="px-2.5 py-1 rounded-md text-xs font-medium bg-brand-50 text-brand-600 hover:bg-brand-100 disabled:opacity-50 transition-colors">
                          {loading === `login-${a.id}` ? <Loader2 className="w-3 h-3 animate-spin" /> : "登录"}
                        </button>
                      )}
                      <button onClick={() => handleDelete(a.id)}
                        className="p-1.5 rounded-md text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Sidebar ──
function Sidebar({ stats, onOpenAccounts }: { stats: QueueStats | null; onOpenAccounts: () => void }) {
  const items = [
    { label: "排队", value: stats?.queued ?? 0, color: "text-blue-600", bg: "bg-blue-50" },
    { label: "处理中", value: stats?.processing ?? 0, color: "text-amber-600", bg: "bg-amber-50" },
    { label: "已完成", value: stats?.ready ?? 0, color: "text-emerald-600", bg: "bg-emerald-50" },
    { label: "失败", value: stats?.failed ?? 0, color: "text-red-600", bg: "bg-red-50" },
  ];
  return (
    <aside className="w-56 shrink-0 bg-slate-900 min-h-screen flex flex-col">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center shrink-0">
            <Sparkles className="w-4.5 h-4.5 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-white tracking-tight">OneKey</h1>
            <p className="text-[10px] text-slate-500 -mt-0.5">电商素材自动化</p>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="p-4 space-y-2">
        <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider px-1 mb-2">任务统计</p>
        {items.map((it) => (
          <div key={it.label} className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-800/50 hover:bg-slate-800 transition-colors">
            <span className="text-xs text-slate-400">{it.label}</span>
            <span className={`text-sm font-bold tabular-nums ${it.color}`}>{it.value}</span>
          </div>
        ))}
        {stats && (
          <div className="flex items-center justify-between px-3 py-2 mt-1">
            <span className="text-xs text-slate-500">并发数</span>
            <span className="text-xs font-medium text-slate-400 tabular-nums">{stats.worker_concurrency}x</span>
          </div>
        )}
      </div>

      {/* Bottom */}
      <div className="mt-auto p-4 border-t border-slate-800 space-y-2">
        <button onClick={onOpenAccounts}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800/50 hover:bg-slate-800 transition-colors text-left">
          <UserCircle className="w-4 h-4 text-slate-400" />
          <span className="text-xs text-slate-300 font-medium">平台账号管理</span>
        </button>
        <div className="flex items-center gap-2 text-[10px] text-slate-600">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span>系统运行中</span>
        </div>
      </div>
    </aside>
  );
}

// ── Campaign Form (modal-like card) ──
function CampaignForm({ onCreated }: { onCreated: () => void }) {
  const [name, setName] = useState("");
  const [sellingPoints, setSellingPoints] = useState("");
  const [category, setCategory] = useState("");
  const [audience, setAudience] = useState("");
  const [platforms, setPlatforms] = useState("xiaohongshu,douyin,taobao");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f && f.type.startsWith("image/")) setFile(f);
  };

  const submit = async () => {
    if (!sellingPoints.trim()) return;
    setLoading(true);
    try {
      const campaign = await api.createCampaign({ name, selling_points: sellingPoints, category, audience, platforms });
      if (file) await api.uploadCampaignImage(campaign.id, file);
      setName(""); setSellingPoints(""); setFile(null);
      onCreated();
    } catch (e) {
      alert(`创建失败: ${e}`);
    }
    setLoading(false);
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4 animate-slide-up">
      <div className="flex items-center gap-2">
        <div className="w-7 h-7 rounded-lg bg-brand-50 flex items-center justify-center">
          <Plus className="w-4 h-4 text-brand-600" />
        </div>
        <h2 className="text-sm font-semibold text-slate-800">新建产品 Campaign</h2>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <input className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:bg-white focus:border-brand-400 focus:ring-2 focus:ring-brand-100 focus:outline-none transition-all"
          placeholder="产品名称" value={name} onChange={(e) => setName(e.target.value)} />
        <input className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:bg-white focus:border-brand-400 focus:ring-2 focus:ring-brand-100 focus:outline-none transition-all"
          placeholder="品类 (drink/food/beauty...)" value={category} onChange={(e) => setCategory(e.target.value)} />
      </div>

      <textarea className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:bg-white focus:border-brand-400 focus:ring-2 focus:ring-brand-100 focus:outline-none transition-all resize-none"
        rows={3} placeholder="核心卖点（每行一个）" value={sellingPoints}
        onChange={(e) => setSellingPoints(e.target.value)} />

      <div className="grid grid-cols-2 gap-3">
        <input className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:bg-white focus:border-brand-400 focus:ring-2 focus:ring-brand-100 focus:outline-none transition-all"
          placeholder="目标人群" value={audience} onChange={(e) => setAudience(e.target.value)} />
        <input className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:bg-white focus:border-brand-400 focus:ring-2 focus:ring-brand-100 focus:outline-none transition-all"
          placeholder="发布平台" value={platforms} onChange={(e) => setPlatforms(e.target.value)} />
      </div>

      {/* Upload zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className={`relative cursor-pointer rounded-lg border-2 border-dashed transition-all p-4 text-center
          ${dragOver ? "border-brand-400 bg-brand-50" : "border-slate-200 hover:border-slate-300 bg-slate-50"}`}
      >
        <label className="cursor-pointer flex items-center justify-center gap-2">
          <Upload className={`w-4 h-4 ${dragOver ? "text-brand-500" : "text-slate-400"}`} />
          <span className="text-sm text-slate-500">
            {file ? <span className="text-brand-600 font-medium">{file.name}</span> : "拖拽或点击上传产品图"}
          </span>
          <input type="file" accept="image/*" className="hidden"
            onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </label>
      </div>

      <button className="w-full px-4 py-2.5 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-2"
        onClick={submit} disabled={loading || !sellingPoints.trim()}>
        {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> 创建中...</> : <><Plus className="w-4 h-4" /> 创建 Campaign</>}
      </button>
    </div>
  );
}

// ── Generate buttons ──
function GenerateBar({ campaign, onUpdate }: { campaign: Campaign; onUpdate: () => void }) {
  const [loading, setLoading] = useState<string | null>(null);
  const hasImage = !!campaign.source_image_filename;

  const generate = async (types: string[], label: string) => {
    if (!hasImage) return;
    setLoading(label);
    try {
      await api.batchCreateTasks(campaign.id, types);
      onUpdate();
    } catch (e) {
      alert(`创建失败: ${e}`);
    }
    setLoading(null);
  };

  return (
    <div className="flex items-center gap-2 flex-wrap p-3 bg-slate-50 rounded-xl border border-slate-100">
      <span className="text-xs font-medium text-slate-500 mr-1">生成素材:</span>
      {Object.entries(TASK_TYPES).map(([key, meta]) => {
        const Icon = ICONS[meta.icon];
        return (
          <button key={key}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-xs font-medium text-slate-600 hover:border-brand-300 hover:text-brand-600 hover:bg-brand-50/50 disabled:opacity-40 disabled:cursor-not-allowed transition-all active:scale-95"
            onClick={() => generate([key], key)} disabled={!!loading || !hasImage}>
            <Icon className="w-3.5 h-3.5" />
            {meta.label}
            {loading === key && <Loader2 className="w-3 h-3 animate-spin" />}
          </button>
        );
      })}
      <div className="w-px h-5 bg-slate-200 mx-1" />
      <button
        className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-medium hover:bg-emerald-700 disabled:opacity-40 disabled:cursor-not-allowed transition-all active:scale-95"
        onClick={() => generate(Object.keys(TASK_TYPES), "all")} disabled={!!loading || !hasImage}>
        <Sparkles className="w-3.5 h-3.5" />
        一键生成全部
        {loading === "all" && <Loader2 className="w-3 h-3 animate-spin" />}
      </button>
    </div>
  );
}

// ── Asset renderer ──
function AssetView({ task }: { task: Task }) {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewLabel, setPreviewLabel] = useState("");

  if (!task.assets.length) return null;
  const imageTypes = ["optimized_image", "whitebg_image", "detail_page_section", "xhs_image", "poster", "storyboard_sheet"];
  const images = task.assets.filter((a) => imageTypes.includes(a.asset_type));
  const videos = task.assets.filter((a) => a.asset_type === "final_video");

  const openPreview = (url: string, label: string) => {
    setPreviewUrl(url);
    setPreviewLabel(label);
  };

  return (
    <div className="space-y-3">
      {images.length > 0 && (
        <div className="grid grid-cols-5 gap-2">
          {images.map((img) => {
            const url = api.assetUrl(task.id, img.id);
            return (
              <div key={img.id} className="group relative cursor-pointer"
                onClick={() => openPreview(url, img.label)}>
                <div className="aspect-square rounded-lg overflow-hidden bg-slate-100 border border-slate-200">
                  <img src={url}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    alt={img.label} loading="lazy" />
                </div>
                {/* Hover overlay */}
                <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 rounded-lg transition-colors flex items-center justify-center">
                  <Maximize2 className="w-4 h-4 text-white opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
                {/* Label */}
                <div className="absolute bottom-0 inset-x-0 bg-gradient-to-t from-black/60 to-transparent rounded-b-lg px-1.5 py-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <p className="text-[10px] text-white truncate">{img.label}</p>
                </div>
              </div>
            );
          })}
        </div>
      )}
      {videos.map((vid) => {
        const url = api.assetUrl(task.id, vid.id);
        return (
          <div key={vid.id} className="relative group">
            <video src={url}
              className="w-full max-w-xs rounded-lg border border-slate-200" controls
              onClick={(e) => e.currentTarget.requestFullscreen()} />
          </div>
        );
      })}
      {/* Preview modal */}
      {previewUrl && (
        <PreviewModal
          url={previewUrl}
          label={previewLabel}
          onClose={() => setPreviewUrl(null)}
        />
      )}
    </div>
  );
}

// ── Task card ──
function TaskCard({ task, onUpdate }: { task: Task; onUpdate: () => void }) {
  const [expanded, setExpanded] = useState(false);
  const meta = TASK_TYPES[task.task_type];
  const Icon = meta ? ICONS[meta.icon] : Package;
  const isReady = task.status === "ready";
  const isFailed = task.status === "failed";
  const isActive = !["queued", "ready", "failed"].includes(task.status);
  const hasContent = isReady && (task.assets.length > 0 || Object.keys(task.platform_copy).length > 0);

  return (
    <div className="group bg-white border border-slate-200 rounded-xl hover:border-slate-300 hover:shadow-sm transition-all overflow-hidden">
      <div className="flex items-center gap-3 p-3">
        {/* Icon */}
        <div className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 transition-colors
          ${isActive ? "bg-amber-50" : isReady ? "bg-emerald-50" : isFailed ? "bg-red-50" : "bg-slate-50"}`}>
          <Icon className={`w-4.5 h-4.5 ${isActive ? "text-amber-500" : isReady ? "text-emerald-600" : isFailed ? "text-red-500" : "text-slate-400"}`} />
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-slate-700">{meta?.label || task.task_type}</span>
            <Badge status={task.status} />
            <span className="text-[10px] text-slate-400">{task.ratio}</span>
          </div>
          {isActive && (
            <div className="mt-1.5 space-y-1">
              <div className="flex justify-between text-[11px] text-slate-400">
                <span>{task.current_stage_detail}</span>
                <span className="tabular-nums">{task.progress_pct}%</span>
              </div>
              <ProgressBar pct={task.progress_pct} />
            </div>
          )}
          {isFailed && (
            <div className="mt-1 text-[11px] text-red-500 line-clamp-1">{task.error.split("\n")[0]}</div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-1 shrink-0">
          {isFailed && (
            <button className="p-1.5 rounded-md text-amber-500 hover:bg-amber-50 transition-colors" title="重试"
              onClick={async () => { await api.retryTask(task.id); onUpdate(); }}>
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          )}
          {hasContent && (
            <button className="p-1.5 rounded-md text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
              onClick={() => setExpanded(!expanded)} title={expanded ? "收起" : "详情"}>
              {expanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
            </button>
          )}
        </div>
      </div>

      {/* Expanded content */}
      {expanded && hasContent && (
        <div className="px-3 pb-3 pt-1 space-y-3 border-t border-slate-100 animate-fade-in">
          <AssetView task={task} />
          {Object.keys(task.platform_copy).length > 0 && (
            <div className="space-y-2">
              {Object.entries(task.platform_copy).map(([platform, copy]: [string, any]) => (
                <div key={platform} className="bg-slate-50 rounded-lg p-2.5 text-xs">
                  <div className="font-semibold text-slate-700 mb-0.5">{platform}</div>
                  {copy?.title && <div className="text-slate-600">{copy.title}</div>}
                  {copy?.body && <div className="text-slate-500 mt-0.5 line-clamp-2 leading-relaxed">{copy.body}</div>}
                  {copy?.tags?.length > 0 && (
                    <div className="flex gap-1 mt-1 flex-wrap">
                      {copy.tags.map((t: string) => (
                        <span key={t} className="text-blue-500 text-[11px]">#{t}</span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
          {/* Publish panel */}
          {isReady && <PublishPanel task={task} onUpdate={onUpdate} />}
        </div>
      )}
    </div>
  );
}

// ── Campaign card ──
function CampaignCard({ campaign, onUpdate }: { campaign: Campaign; onUpdate: () => void }) {
  const [expanded, setExpanded] = useState(false);
  const tasksByType: Record<string, Task[]> = {};
  campaign.tasks.forEach((t) => {
    if (!tasksByType[t.task_type]) tasksByType[t.task_type] = [];
    tasksByType[t.task_type].push(t);
  });

  const readyCount = campaign.tasks.filter((t) => t.status === "ready").length;
  const totalCount = campaign.tasks.length;

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow overflow-hidden animate-slide-up">
      {/* Header */}
      <div className="flex items-center gap-3 p-4 cursor-pointer hover:bg-slate-50/50 transition-colors"
        onClick={() => setExpanded(!expanded)}>
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-500 to-brand-600 flex items-center justify-center shrink-0">
          <Package className="w-5 h-5 text-white" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-slate-800 truncate">{campaign.name || "未命名产品"}</h3>
            <span className="text-[10px] text-slate-400 font-mono">{campaign.id}</span>
          </div>
          <div className="flex items-center gap-3 mt-0.5">
            <span className="text-xs text-slate-500 truncate">{campaign.category || "未分类"}</span>
            {campaign.source_image_filename ? (
              <span className="inline-flex items-center gap-0.5 text-[10px] text-emerald-600">
                <CheckCircle2 className="w-3 h-3" /> 已传图
              </span>
            ) : (
              <span className="inline-flex items-center gap-0.5 text-[10px] text-slate-400">
                <AlertCircle className="w-3 h-3" /> 未传图
              </span>
            )}
            {totalCount > 0 && (
              <span className="text-[10px] text-slate-400">{readyCount}/{totalCount} 完成</span>
            )}
          </div>
        </div>

        {/* Delete */}
        <button className="p-2 rounded-lg text-slate-300 hover:text-red-500 hover:bg-red-50 transition-colors"
          onClick={(e) => {
            e.stopPropagation();
            if (confirm("删除此 Campaign 及所有素材？")) {
              api.deleteCampaign(campaign.id).then(() => onUpdate());
            }
          }}>
          <Trash2 className="w-4 h-4" />
        </button>

        <div className="p-1 text-slate-400">
          {expanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </div>
      </div>

      {/* Expanded */}
      {expanded && (
        <div className="px-4 pb-4 space-y-3 animate-fade-in">
          {/* Selling points preview */}
          {campaign.selling_points && (
            <div className="text-xs text-slate-500 bg-slate-50 rounded-lg p-2.5 line-clamp-2 leading-relaxed">
              {campaign.selling_points}
            </div>
          )}

          <GenerateBar campaign={campaign} onUpdate={onUpdate} />

          {/* Tasks */}
          {totalCount === 0 ? (
            <div className="text-center py-8">
              <p className="text-xs text-slate-400">暂无素材，点击上方按钮开始生成</p>
            </div>
          ) : (
            <div className="space-y-2">
              {campaign.tasks.map((t) => (
                <TaskCard key={t.id} task={t} onUpdate={onUpdate} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ── Main App ──
export default function App() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [stats, setStats] = useState<QueueStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAccounts, setShowAccounts] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [c, s] = await Promise.all([api.listCampaigns(), api.queueStats()]);
      setCampaigns(c);
      setStats(s);
    } catch (e) {
      console.error("refresh failed", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 3000);
    return () => clearInterval(interval);
  }, [refresh]);

  return (
    <div className="flex min-h-screen bg-slate-50">
      <Sidebar stats={stats} onOpenAccounts={() => setShowAccounts(true)} />

      {/* Account modal */}
      {showAccounts && (
        <AccountModal onClose={() => setShowAccounts(false)} onUpdate={refresh} />
      )}

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        {/* Top bar */}
        <header className="sticky top-0 z-10 bg-white/80 backdrop-blur-md border-b border-slate-200 px-6 py-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-800">产品 Campaigns</h2>
              <p className="text-xs text-slate-400 mt-0.5">管理产品素材的生成与发布</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-slate-400">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              实时同步
            </div>
          </div>
        </header>

        {/* Content grid */}
        <div className="p-6 grid grid-cols-12 gap-5 max-w-7xl">
          {/* Left: form */}
          <div className="col-span-4">
            <div className="sticky top-24">
              <CampaignForm onCreated={refresh} />
            </div>
          </div>

          {/* Right: campaign list */}
          <div className="col-span-8 space-y-3">
            {loading ? (
              <div className="space-y-3">
                {[1, 2].map((i) => (
                  <div key={i} className="bg-white rounded-xl border border-slate-200 p-4">
                    <div className="flex items-center gap-3">
                      <div className="skeleton w-10 h-10 rounded-xl" />
                      <div className="flex-1 space-y-2">
                        <div className="skeleton h-4 w-32 rounded" />
                        <div className="skeleton h-3 w-48 rounded" />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : campaigns.length === 0 ? (
              <div className="bg-white rounded-xl border border-slate-200">
                <EmptyState icon={Package} title="暂无 Campaign" hint="在左侧创建你的第一个产品 Campaign" />
              </div>
            ) : (
              campaigns.map((c) => (
                <CampaignCard key={c.id} campaign={c} onUpdate={refresh} />
              ))
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
