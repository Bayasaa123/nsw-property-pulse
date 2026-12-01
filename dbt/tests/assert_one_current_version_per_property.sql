select
    property_id,
    count(*) as current_versions
from {{ ref('dim_property') }}
where is_current
group by property_id
having count(*) > 1