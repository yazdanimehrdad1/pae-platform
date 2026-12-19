import { describe, expect, it } from 'vitest';
import { ApiError } from '@/api/client';
import { siteFieldErrors } from '@/features/simulation/lib/validationErrors';

describe('siteFieldErrors', () => {
  it('maps FastAPI validation errors to editor fields, and site-wide ones to the summary', () => {
    const error = new ApiError(422, {
      detail: [
        { loc: ['body', 'bess', 0, 'inverter', 's_rated_kva'], msg: 'Input should be greater than 0' },
        { loc: ['body'], msg: "Value error, bess1: unknown collector 'mv3'" },
      ],
    });
    const errors = siteFieldErrors(error);
    expect(errors.byPath.get('bess.0.inverter.s_rated_kva')).toEqual(['Input should be greater than 0']);
    expect(errors.messages).toEqual([
      'bess.0.inverter.s_rated_kva: Input should be greater than 0',
      "bess1: unknown collector 'mv3'",
    ]);
  });

  it('keeps any other error as one message', () => {
    const errors = siteFieldErrors(new ApiError(409, { detail: "'2bess_1pv' is the active site: stop the simulation first" }));
    expect(errors.byPath.size).toBe(0);
    expect(errors.messages).toEqual(["'2bess_1pv' is the active site: stop the simulation first"]);
  });
});
