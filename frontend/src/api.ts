const BASE = "/api";

// ── Types ──

export interface Task {
  id: string;
  campaign_id: string;
  task_type: string;
  status: string;
  priority: number;
  ratio: string;
  segment_duration: number;
  analysis: Record<string, unknown>;
  brief: Record<string, unknown>;
  storyboard: Record<string, unknown>;
  platform_copy: Record<string, unknown>;
  created_at: string | null;
  completed_at: string | null;
  error: string;
  current_stage_detail: string;
  progress_pct: number;
  publish_status: string;
  assets: Asset[];
}

export interface Asset {
  id: number;
  task_id: string;
  asset_type: string;
  label: string;
  file_path: string;
  remote_url: string;
}

export interface Campaign {
  id: string;
  status: string;
  name: string;
  selling_points: string;
  category: string;
  audience: string;
  tone: string;
  platforms: string;
  source_image_filename: string;
  created_at: string | null;
  updated_at: string | null;
  tasks: Task[];
}

export interface QueueStats {
  queued: number;
  processing: number;
  ready: number;
  failed: number;
  total: number;
  worker_concurrency: number;
}

export interface PlatformAccount {
  id: number;
  platform: string;
  account_name: string;
  is_active: boolean;
  logged_in: boolean;
  last_used_at: string | null;
  created_at: string | null;
}

export interface PublishRecord {
  id: number;
  task_id: string;
  platform: string;
  account_id: number | null;
  status: string;
  published_url: string;
  published_at: string | null;
  message: string;
  created_at: string | null;
}

// ── Task type metadata ──

export type IconName = "video" | "image" | "layers" | "book-open" | "share-2";

export const TASK_TYPES: Record<string, { label: string; icon: IconName; desc: string }> = {
  video:       { label: "产品视频",     icon: "video",    desc: "AI短视频 9:16/16:9" },
  whitebg:     { label: "白底主图",     icon: "image",    desc: "纯白底 800×800 商品图" },
  detail_page: { label: "详情页",       icon: "layers",   desc: "750px 详情页长图" },
  xhs_image:   { label: "小红书图文",   icon: "book-open", desc: "3:4 种草图文 3-6张" },
  poster:      { label: "朋友圈海报",   icon: "share-2",   desc: "9:16 营销海报" },
};

// ── Fetch helper ──

async function request<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json();
}

// ── Campaign API ──

export const api = {
  // Campaigns
  listCampaigns: () => request<Campaign[]>("/campaigns"),
  getCampaign: (id: string) => request<Campaign>(`/campaigns/${id}`),
  createCampaign: (data: Partial<Campaign>) =>
    request<Campaign>("/campaigns", { method: "POST", body: JSON.stringify(data) }),
  updateCampaign: (id: string, data: Partial<Campaign>) =>
    request<Campaign>(`/campaigns/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  deleteCampaign: (id: string) =>
    fetch(`${BASE}/campaigns/${id}`, { method: "DELETE" }),
  uploadCampaignImage: async (campaignId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${BASE}/files/campaigns/${campaignId}/upload`, {
      method: "POST",
      body: form,
    });
    return res.json();
  },

  // Task creation under campaign
  createTask: (campaignId: string, taskType: string, ratio: string = "9:16") =>
    request<Task>(`/campaigns/${campaignId}/tasks`, {
      method: "POST",
      body: JSON.stringify({ campaign_id: campaignId, task_type: taskType, ratio }),
    }),
  batchCreateTasks: (campaignId: string, taskTypes: string[]) =>
    request<Task[]>(`/campaigns/${campaignId}/tasks/batch`, {
      method: "POST",
      body: JSON.stringify({ campaign_id: campaignId, task_types: taskTypes }),
    }),

  // Tasks
  listTasks: (campaignId?: string) =>
    request<Task[]>(`/tasks${campaignId ? `?campaign_id=${campaignId}` : ""}`),
  getTask: (id: string) => request<Task>(`/tasks/${id}`),
  retryTask: (id: string) => request<Task>(`/tasks/${id}/retry`, { method: "POST" }),
  deleteTask: (id: string) => fetch(`${BASE}/tasks/${id}`, { method: "DELETE" }),

  // Stats
  queueStats: () => request<QueueStats>("/tasks/stats/queue"),

  // Assets
  assetUrl: (taskId: string, assetId: number) =>
    `${BASE}/files/${taskId}/assets/${assetId}`,

  // Platform accounts
  listAccounts: (platform?: string) =>
    request<PlatformAccount[]>(`/accounts${platform ? `?platform=${platform}` : ""}`),
  createAccount: (platform: string, account_name: string = "") =>
    request<PlatformAccount>("/accounts", { method: "POST", body: JSON.stringify({ platform, account_name }) }),
  deleteAccount: (id: number) => fetch(`${BASE}/accounts/${id}`, { method: "DELETE" }),
  loginAccount: async (id: number) => {
    // Login can take minutes (user needs to scan QR), use long timeout
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 600000); // 10 min
    try {
      const res = await fetch(`${BASE}/accounts/${id}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
      });
      return res.json();
    } finally {
      clearTimeout(timeout);
    }
  },
  listPlatforms: () => request<{ id: string; label: string }[]>("/accounts/platforms"),

  // Publishing
  publishTask: (taskId: string, platform: string, accountId: number) =>
    request<PublishRecord>(`/tasks/${taskId}/publish`, {
      method: "POST",
      body: JSON.stringify({ platform, account_id: accountId }),
    }),
  getPublishRecords: (taskId: string) =>
    request<PublishRecord[]>(`/tasks/${taskId}/publish-records`),
};
