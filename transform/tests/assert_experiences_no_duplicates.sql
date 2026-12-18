-- Fails when two experience rows sit within 300 m of each other and share a sport, so one resort listed
-- twice (an own page and a directory) cannot become two pins. Fix: merge the rows, keep the provider's own page.
-- If they really are different offers at one place, add the pair to `reviewed`.
with reviewed(a, b) as (
    values ('alcaraz-sf-adult-tennis-camp', 'alcaraz-sf-junior-tennis-camp'),  -- junior and adult camps, same club, different offers
           ('alcaraz-sd-adult-tennis-camp', 'alcaraz-sd-junior-tennis-camp'),  -- same, San Diego (Clairemont HS)
           ('osu-nike-adult-tennis-camp', 'osu-nike-tennis-camp'),             -- Oregon State: adult 18+ day camp vs youth 11-18 five-day camp, different offers
           ('nike-adult-tennis-steamboat', 'nike-tennis-steamboat-junior')    -- Steamboat Tennis & Pickleball Complex: adult 18+ weekend camp vs junior 8-18 day camp, different offers
)
select x.experience_key as experience_a, y.experience_key as experience_b, 'possible duplicate experience (same place, shared sport)' as problem
from {{ ref('stg_experiences') }} x
join {{ ref('stg_experiences') }} y
  on x.experience_key < y.experience_key
 and sqrt(power((x.lat - y.lat) * 111.0, 2) + power((x.lon - y.lon) * 111.0 * cos(radians(x.lat)), 2)) < 0.3
 and len(list_intersect(string_split(x.sports, ';'), string_split(y.sports, ';'))) > 0
where not exists (
    select 1 from reviewed r
    where (r.a = x.experience_key and r.b = y.experience_key) or (r.a = y.experience_key and r.b = x.experience_key)
)
