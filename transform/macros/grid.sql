{# Grid bucketing for nearby-point joins (docs/scale.md). A range join on lat/lon (`abs(a.lat - b.lat) < r`, `lat between ...`)
   compares every pair of points, so build time grows with the square of the data. Instead, give each point its grid cell and
   equi-join on (cell_y, cell_x) against its own and the 8 neighbouring cells; the exact distance test then runs on that small set.
   The cell must be at least the join radius (in degrees, on both axes) so the 3x3 block covers it. Compute the neighbour cell in
   a CTE (cy + dy.d as ny), not inside the ON clause: there DuckDB falls back to a nested-loop join (int_court_pairs). #}

{% macro grid_cell(coord, cell) -%}
    cast(floor(({{ coord }}) / {{ cell }}) as bigint)
{%- endmacro %}

{# -1, 0, 1: cross join it twice (dy, dx) to probe the 3x3 block around a cell #}
{% macro grid_offsets() -%}
    (select -1 as d union all select 0 union all select 1)
{%- endmacro %}
