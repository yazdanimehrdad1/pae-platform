-- Sizing results now explain themselves (need, candidate_basis, recommended_by and a verdict per
-- size): results stored in the old shape can't be read, so they are cleared (run the study again).
UPDATE sizing_studies SET result = NULL;
