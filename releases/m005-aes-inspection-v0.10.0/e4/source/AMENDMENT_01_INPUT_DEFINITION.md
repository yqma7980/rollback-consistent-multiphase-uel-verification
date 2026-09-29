# Technical amendment 01, before admitted native data

S01 built-in qualification stopped in the input processor: initial ALLN zero
constraints and later individual-node OP=MOD constraints were treated as
conflicting constraints, not replacement of the same definition. There are
no admitted numerical results from S01; its full directory is retained.

Fix only: each step specifies OP=NEW and then explicitly restores ALL 3 DOFs
of every node to the same intended affine displacement. No material, mesh,
amplitude, tolerance or fault intervention changes. Original decks remain in
decks/; corrected decks in decks_v2/. Retry uses new attempt S01R. The failed
launch counts toward the fixed 16-attempt budget.
