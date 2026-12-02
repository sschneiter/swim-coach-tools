# Supabase setup

One-time steps to bring up the database and storage for the meet program reader.

## 1. Create the Supabase project

- New project in [supabase.com](https://supabase.com).
- Region close to your users.
- Save the **Project URL** and **service_role key** for `backend/.env` (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`).
- Save the **anon key** for the Lovable frontend.

## 2. Run the schema

In **SQL Editor**, paste the contents of `schema.sql` and run.

This creates: `profiles`, `programs`, `selections`, `usage_events`, `subscription_events`, the `record_highlight_usage(p_user_id, p_program_id)` function, the `handle_new_user` trigger on `auth.users`, and RLS policies.

## 3. Create storage buckets

In **Storage → Buckets**:

- **originals** (private) — uploaded meet program PDFs
- **highlighted** (private) — output PDFs

Make sure both are **not** marked Public. The backend will mint short-lived signed URLs for downloads.

### Storage RLS

For the **originals** bucket, add a policy so authenticated users can upload to their own folder (path prefix `<user_id>/...`):

```sql
-- Allow authenticated users to insert into their own folder of `originals`
create policy "upload_own_originals" on storage.objects
    for insert to authenticated
    with check (
        bucket_id = 'originals'
        and auth.uid()::text = (storage.foldername(name))[1]
    );

-- Allow authenticated users to read their own files (for previews)
create policy "read_own_originals" on storage.objects
    for select to authenticated
    using (
        bucket_id = 'originals'
        and auth.uid()::text = (storage.foldername(name))[1]
    );

-- Same pattern for highlighted (writes happen from the backend with the
-- service role, but reads might come from the frontend via signed URLs)
create policy "read_own_highlighted" on storage.objects
    for select to authenticated
    using (
        bucket_id = 'highlighted'
        and auth.uid()::text = (storage.foldername(name))[1]
    );
```

## 4. Auth providers

Auth → Providers → enable **Email (magic link)** and **Google** (Google OAuth needs a client ID/secret from Google Cloud Console; see Supabase docs).

## 5. Smoke test

Sign up a user from the Supabase Auth dashboard or via the Lovable app — confirm a row appears in `public.profiles` automatically (proof the trigger fires).
