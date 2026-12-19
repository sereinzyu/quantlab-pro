import { describe, it, expect } from 'vitest'
import { errorMessage } from '../client'

describe('前端 API 错误处理', () => {
  it('提取后端结构化错误', () => {
    expect(errorMessage({ response: { data: { error: '参数校验失败' } } })).toBe('参数校验失败')
  })
  it('回退到异常消息', () => {
    expect(errorMessage({ message: 'Network Error' })).toBe('Network Error')
  })
  it('无信息时给出默认值', () => {
    expect(errorMessage({})).toBe('请求失败')
  })
})
