-- models/staging/stg_transactions.sql
-- Staging layer: clean and standardize raw transactions
-- Runs after ingestion pipeline loads data into PostgreSQL

{{ config(materialized='view') }}

with raw as (
    select
        id,
        account_id,
        category_id,
        amount,
        description,
        transaction_date,
        transaction_type,
        is_recurring,
        created_at
    from {{ source('finance_coach', 'transactions') }}
    where transaction_date is not null
      and amount is not null
),

cleaned as (
    select
        id                                          as transaction_id,
        account_id,
        category_id,
        abs(amount)                                 as amount,
        transaction_type,
        -- Normalize sign: debits negative, credits positive
        case
            when transaction_type = 'debit'  then -abs(amount)
            when transaction_type = 'credit' then  abs(amount)
        end                                         as signed_amount,
        trim(description)                           as description,
        date_trunc('day', transaction_date)::date   as transaction_date,
        date_trunc('month', transaction_date)::date as transaction_month,
        extract(year  from transaction_date)::int   as transaction_year,
        is_recurring,
        created_at
    from raw
)

select * from cleaned
