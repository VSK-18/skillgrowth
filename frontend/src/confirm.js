import { ElMessageBox } from 'element-plus'

// ElMessageBox.confirm rejects with 'cancel' / 'close' when the user backs
// out; awaiting it bare turned every cancel into an unhandled rejection.
// Resolves true when confirmed, false when cancelled or closed.
export async function confirmAction(message, title, options) {
  try {
    await ElMessageBox.confirm(message, title, options)
    return true
  } catch (action) {
    if (action === 'cancel' || action === 'close') return false
    throw action
  }
}
