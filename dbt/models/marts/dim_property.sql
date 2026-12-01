with snapshot as (

    select * from {{ ref('snap_property') }}

)

select 
    md5(concat_ws('|', property_id, dbt_valid_from)) as property_version_key,
    property_id,
    address,
    suburb,
    postcode,
    area_sqm,
    property_type,
    primary_purpose,
    legal_description,
    dbt_valid_from as valid_from,
    dbt_valid_to as valid_to,
    dbt_valid_to is null as is_current
from snapshot