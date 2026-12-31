import { describe, expect, it, vi } from 'vitest'
import { ElMessageBox } from 'element-plus'
import { confirmAction } from './confirm.js'

vi.mock('element-plus', () => ({ ElMessageBox: { confirm: vi.fn() } }))

describe('confirmAction', () => {
  it('resolves true when the user confirms', async () => {
    ElMessageBox.confirm.mockResolvedValueOnce('confirm')
    await expect(confirmAction('Delete?', 'Confirm')).resolves.toBe(true)
    expect(ElMessageBox.confirm).toHaveBeenCalledWith('Delete?', 'Confirm', undefined)
  })

  it.each(['cancel', 'close'])('resolves false when the dialog is %s-ed', async (action) => {
    ElMessageBox.confirm.mockRejectedValueOnce(action)
    await expect(confirmAction('Delete?', 'Confirm')).resolves.toBe(false)
  })

  it('rethrows anything that is not a cancel', async () => {
    ElMessageBox.confirm.mockRejectedValueOnce(new Error('boom'))
    await expect(confirmAction('Delete?', 'Confirm')).rejects.toThrow('boom')
  })
})
