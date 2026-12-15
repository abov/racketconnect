-- Groups courts into facilities: connected components of the "within N metres" graph (int_court_pairs, both directions).
-- Portable SQL (no recursion, no UDFs), hook and contract: on each pass every node hooks onto the smallest id among
-- itself and its neighbours, then jumps once more (takes its hook's hook). The edge list is then rewritten onto the new
-- labels, dropping edges inside one label, so it shrinks fast (416k pairs -> ~1k after one pass -> 0 after three in
-- 2026-12). Courts follow their label through each pass; a court with no pairs keeps its own id. The result equals plain
-- min-label propagation: every court ends with the smallest court_id in its group.
-- `changed_in_last_pass` is true for a court whose label still has an edge after the last pass, i.e. another pass would
-- change something; assert_clusters_converged fails on any such court (raise `passes` then).
{% set passes = 6 %}

with e0 as (
    select court_a as a, court_b as b from {{ ref('int_court_pairs') }}
),

l0 as (
    select court_id, court_id as label from {{ ref('stg_osm_courts') }}
)
{% for i in range(1, passes + 1) %}
, h{{ i }} as (
    select a as node, least(a, min(b)) as hook
    from e{{ i - 1 }}
    group by a
)
, m{{ i }} as (
    select h.node, least(h.hook, coalesce(j.hook, h.hook)) as label
    from h{{ i }} h
    left join h{{ i }} j on j.node = h.hook
)
, e{{ i }} as (
    select distinct ma.label as a, mb.label as b
    from e{{ i - 1 }} e
    join m{{ i }} ma on ma.node = e.a
    join m{{ i }} mb on mb.node = e.b
    where ma.label <> mb.label
)
, l{{ i }} as (
    select l.court_id, coalesce(m.label, l.label) as label
    from l{{ i - 1 }} l
    left join m{{ i }} m on m.node = l.label
)
{% endfor %}

select
    l.court_id,
    l.label                                                         as cluster_label,
    l.label in (select a from e{{ passes }})                        as changed_in_last_pass
from l{{ passes }} l
