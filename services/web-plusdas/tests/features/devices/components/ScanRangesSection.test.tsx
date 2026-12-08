// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import type { DeviceRecord } from '@/api/types/devices';
import type { ScanRangesEditor } from '@/features/devices/hooks/useScanRangesEditor';
import { ScanRangesSection } from '@/features/devices/components/ScanRangesSection';

const RECORD = {
  scan_ranges_locked: true,
  scan_ranges: { holding: [{ start_index: 100, count: 5 }], input: [], coils: [] },
} as unknown as DeviceRecord;

function editorOf(overrides: Partial<ScanRangesEditor> = {}): ScanRangesEditor {
  return {
    isEditing: false, draft: null, isDraftValid: false, isSaving: false, isResetting: false,
    startEditing: vi.fn(), cancelEditing: vi.fn(), addRow: vi.fn(), removeRow: vi.fn(), updateRow: vi.fn(),
    save: vi.fn(), reset: vi.fn(),
    ...overrides,
  };
}

describe('ScanRangesSection', () => {
  it('shows the ranges as a table and starts editing', () => {
    const editor = editorOf();
    render(<ScanRangesSection liveDevice={RECORD} editor={editor} canEdit />);
    const cells = screen.getAllByRole('cell').map(cell => cell.textContent);
    expect(cells).toEqual(['Holding', '100', '104', '5']);
    fireEvent.click(screen.getByRole('button', { name: /Edit Scan Ranges/ }));
    expect(editor.startEditing).toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: /Reset to Auto/ }));
    expect(editor.reset).toHaveBeenCalled();
  });

  it('says loading before the record arrives, and edit is off', () => {
    render(<ScanRangesSection liveDevice={undefined} editor={editorOf()} canEdit />);
    expect(screen.getByText('Loading...')).toBeTruthy();
    expect((screen.getByRole('button', { name: /Edit Scan Ranges/ }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('cannot edit on a phone, nor reset ranges that are not locked', () => {
    render(<ScanRangesSection liveDevice={{ ...RECORD, scan_ranges_locked: false }} editor={editorOf()} canEdit={false} />);
    expect((screen.getByRole('button', { name: /Edit Scan Ranges/ }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole('button', { name: /Reset to Auto/ }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('edits the draft rows and saves only a valid draft', () => {
    const draft = { holding: [{ start_index: '100', count: '5' }], input: [], coils: [] };
    const editor = editorOf({ isEditing: true, draft, isDraftValid: false });
    const { rerender } = render(<ScanRangesSection liveDevice={RECORD} editor={editor} canEdit />);
    expect(screen.getAllByText('No ranges')).toHaveLength(2);
    expect((screen.getByRole('button', { name: /Save & Lock/ }) as HTMLButtonElement).disabled).toBe(true);

    fireEvent.change(screen.getByDisplayValue('100'), { target: { value: '200' } });
    expect(editor.updateRow).toHaveBeenCalledWith('holding', 0, 'start_index', '200');

    const validEditor = { ...editor, isDraftValid: true };
    rerender(<ScanRangesSection liveDevice={RECORD} editor={validEditor} canEdit />);
    fireEvent.click(screen.getByRole('button', { name: /Save & Lock/ }));
    expect(editor.save).toHaveBeenCalled();
  });
});
