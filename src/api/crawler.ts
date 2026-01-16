/**
 * 爬虫 API
 */
import http from './http'

/**
 * 小红书爬取请求参数
 */
export interface XhsCrawlRequest {
  keyword: string                 // 搜索关键词
  max_count?: number              // 最大采集数量，默认20
  sort_type?: 'general' | 'popularity_descending' | 'time_descending'  // 排序方式
  note_type?: 0 | 1 | 2           // 笔记类型: 0=全部 1=视频 2=图文
  crawl_comments?: boolean        // 是否采集评论，默认true
  max_comments_per_note?: number  // 每个笔记最大评论数，默认50
  crawl_sub_comments?: boolean    // 是否采集二级评论，默认true
  crawl_interval?: number         // 爬取间隔（秒），默认1.5
}

/**
 * 爬取进度响应
 */
export interface CrawlProgress {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'stopped'
  total_notes: number
  crawled_notes: number
  total_comments: number
  current_note: string
  error: string | null
  started_at: string | null
  finished_at: string | null
}

/**
 * 启动小红书关键词搜索爬取
 */
export const xhsSearchCrawl = (data: XhsCrawlRequest): Promise<{
  task_id: string
  keyword: string
  max_count: number
}> => {
  return http.post('/api/crawler/xhs/search', data)
}

/**
 * 获取小红书爬取任务进度
 */
export const xhsGetProgress = (taskId: string): Promise<CrawlProgress> => {
  return http.get(`/api/crawler/xhs/progress/${taskId}`)
}

/**
 * 停止小红书爬取任务
 */
export const xhsStopTask = (taskId: string): Promise<void> => {
  return http.post(`/api/crawler/xhs/stop/${taskId}`)
}

/**
 * 获取爬虫运行状态
 */
export const getCrawlerStatus = (): Promise<{
  running_tasks: Array<{
    task_id: number
    platforms: string[]
    progress: number
    content_count: number
    status: string
  }>
}> => {
  return http.get('/api/crawler/status')
}


// ==================== 抖音爬虫 API ====================

/**
 * 抖音爬取请求参数
 */
export interface DouyinCrawlRequest {
  keyword: string                 // 搜索关键词
  max_count?: number              // 最大采集数量，默认20
  sort_type?: 0 | 1 | 2           // 排序方式: 0=综合 1=最多点赞 2=最新发布
  publish_time?: 0 | 1 | 7 | 180  // 发布时间: 0=不限 1=一天内 7=一周内 180=半年内
  crawl_comments?: boolean        // 是否采集评论，默认true
  max_comments_per_video?: number // 每个视频最大评论数，默认50
  crawl_sub_comments?: boolean    // 是否采集二级评论，默认true
  crawl_interval?: number         // 爬取间隔（秒），默认1.5
}

/**
 * 抖音爬取进度响应
 */
export interface DouyinCrawlProgress {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'stopped'
  total_videos: number
  crawled_videos: number
  total_comments: number
  current_video: string
  error: string | null
  started_at: string | null
  finished_at: string | null
}

/**
 * 启动抖音关键词搜索爬取
 */
export const douyinSearchCrawl = (data: DouyinCrawlRequest): Promise<{
  task_id: string
  keyword: string
  max_count: number
}> => {
  return http.post('/api/crawler/douyin/search', data)
}

/**
 * 获取抖音爬取任务进度
 */
export const douyinGetProgress = (taskId: string): Promise<DouyinCrawlProgress> => {
  return http.get(`/api/crawler/douyin/progress/${taskId}`)
}

/**
 * 停止抖音爬取任务
 */
export const douyinStopTask = (taskId: string): Promise<void> => {
  return http.post(`/api/crawler/douyin/stop/${taskId}`)
}


// ==================== 快手爬虫 API ====================

/**
 * 快手爬取请求参数
 */
export interface KuaishouCrawlRequest {
  keyword: string                 // 搜索关键词
  max_count?: number              // 最大采集数量，默认20
  crawl_comments?: boolean        // 是否采集评论，默认true
  max_comments_per_video?: number // 每个视频最大评论数，默认50
  crawl_sub_comments?: boolean    // 是否采集二级评论，默认true
  crawl_interval?: number         // 爬取间隔（秒），默认1.5
}

/**
 * 快手爬取进度响应
 */
export interface KuaishouCrawlProgress {
  task_id: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'stopped'
  total_videos: number
  crawled_videos: number
  total_comments: number
  current_video: string
  error: string | null
  started_at: string | null
  finished_at: string | null
}

/**
 * 启动快手关键词搜索爬取
 */
export const kuaishouSearchCrawl = (data: KuaishouCrawlRequest): Promise<{
  task_id: string
  keyword: string
  max_count: number
}> => {
  return http.post('/api/crawler/kuaishou/search', data)
}

/**
 * 获取快手爬取任务进度
 */
export const kuaishouGetProgress = (taskId: string): Promise<KuaishouCrawlProgress> => {
  return http.get(`/api/crawler/kuaishou/progress/${taskId}`)
}

/**
 * 停止快手爬取任务
 */
export const kuaishouStopTask = (taskId: string): Promise<void> => {
  return http.post(`/api/crawler/kuaishou/stop/${taskId}`)
}
