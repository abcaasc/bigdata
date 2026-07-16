/**
 * usePageData — 通用页面数据加载 Hook
 *
 * 解决三大核心问题：
 * 1. 路由切换时数据不触发请求
 * 2. 快速切换路由导致竞态（旧请求覆盖新数据）
 * 3. 页面间切换重复请求（缓存控制）
 */
import { ref, watch, onActivated, onMounted, shallowRef } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'

/**
 * 内存缓存（模块级，所有实例共享）
 * key -> { data, timestamp, promise }
 */
const globalCache = new Map()

/**
 * @param {Function} fetcher - 数据请求函数，接收 { signal, route } 参数
 * @param {Object} [options]
 * @param {boolean} [options.immediate=true]  - 是否在 mount 时发起请求
 * @param {number}  [options.staleTime=60000] - 缓存过期时间（毫秒），默认 60s
 * @param {Function} [options.getKey]         - 自定义缓存 key，默认使用 route.fullPath
 * @param {boolean}  [options.showError=true] - 失败时是否弹 Message
 * @param {any}      [options.initialValue=null] - data 初始值，数组页面应传 []
 * @returns {{ data, loading, error, refetch }}
 */
export function usePageData(fetcher, options = {}) {
  const {
    immediate = true,
    staleTime = 60000,
    showError = true,
    getKey,
    initialValue = null,
  } = options

  const route = useRoute()
  const data = ref(initialValue)
  const loading = ref(false)
  const error = ref(null)

  /** 当前请求的 AbortController */
  let currentController = null

  /** 当前组件是否还挂载着 */
  let isMounted = true

  function resolveKey() {
    return getKey ? getKey(route) : route.fullPath
  }

  async function refetch() {
    const key = resolveKey()

    // 0. 检查缓存
    const cached = globalCache.get(key)
    if (cached && Date.now() - cached.timestamp < staleTime) {
      data.value = cached.data
      error.value = null
      loading.value = false
      return cached.data
    }

    // 1. 如果有相同 key 正在请求，复用 Promise
    if (cached && cached.promise) {
      try {
        const result = await cached.promise
        if (isMounted) {
          data.value = result
          error.value = null
        }
        return result
      } catch (e) {
        if (isMounted && e?.name !== 'AbortError') {
          error.value = e.message || '请求失败'
        }
        throw e
      } finally {
        if (isMounted) loading.value = false
      }
    }

    // 2. 取消上一次未完成的请求
    if (currentController) {
      currentController.abort()
    }
    const controller = new AbortController()
    currentController = controller

    loading.value = true
    error.value = null

    // 占位 Promise 防止并发重复请求
    const requestPromise = (async () => {
      try {
        const result = await fetcher({ signal: controller.signal, route })
        if (controller.signal.aborted) return null

        // 写入缓存
        globalCache.set(key, { data: result, timestamp: Date.now(), promise: null })

        if (isMounted) {
          data.value = result
          error.value = null
        }
        return result
      } catch (e) {
        if (e?.name === 'AbortError' || e?.name === 'CanceledError') return null
        if (isMounted) {
          error.value = e?.response?.data?.detail || e?.message || '请求失败'
          if (showError) {
            ElMessage.error(`数据加载失败: ${error.value}`)
          }
        }
        throw e
      } finally {
        if (isMounted) {
          loading.value = false
        }
        // 清理 promise 引用
        const current = globalCache.get(key)
        if (current && current.promise === requestPromise) {
          current.promise = null
        }
      }
    })()

    // 缓存住 promise 用于去重
    globalCache.set(key, {
      ...globalCache.get(key),
      promise: requestPromise,
    })

    return requestPromise
  }

  // 路由变化时自动 refetch
  watch(() => route.fullPath, () => {
    refetch()
  })

  // 首次挂载
  onMounted(() => {
    isMounted = true
    if (immediate) refetch()
  })

  // 组件卸载标记
  watch(() => isMounted, (val) => {
    if (!val && currentController) {
      currentController.abort()
    }
  })

  // 暴露手动清理
  function cleanup() {
    isMounted = false
    if (currentController) {
      currentController.abort()
    }
  }

  return { data, loading, error, refetch, cleanup }
}
