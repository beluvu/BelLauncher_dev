-- Google identity is unique in both directions. The mapping is never exposed by the Data API.
create schema if not exists beluvu_private;
revoke all on schema beluvu_private from public, anon, authenticated;
create table beluvu_private.google_players (
    user_id uuid primary key references auth.users(id) on delete cascade,
    player_key text not null unique references public.players(key_hash) on delete cascade
);
alter table beluvu_private.google_players enable row level security;
revoke all on beluvu_private.google_players from public, anon, authenticated;

-- The client proves ownership of an old profile with its existing local key, never with a nickname.
create function public.social_google(p_key text default null, p_nick text default null, p_link boolean default false)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    uid uuid := auth.uid();
    account text;
    player text;
begin
    if uid is null or (auth.jwt()->'app_metadata'->>'provider') is distinct from 'google'
       or not exists (select from auth.identities i where i.user_id = uid and i.provider = 'google')
       or not exists (select from auth.sessions s where s.user_id = uid
                      and s.id::text = auth.jwt()->>'session_id') then
        raise exception 'Требуется вход через Google' using errcode = '42501';
    end if;
    perform pg_advisory_xact_lock(hashtextextended(uid::text, 0));
    select player_key into account from beluvu_private.google_players where user_id = uid;
    if account is not null then
        if p_link and account is distinct from p_key then
            raise exception 'Этот аккаунт Google уже связан с другим профилем';
        end if;
    else
        if not p_link and p_nick is null then
            return jsonb_build_object('needsNick', true);
        end if;
        perform public._check_key(p_key);
        if p_link then
            if not exists (select from public.players where key_hash = p_key) then
                raise exception 'На этом устройстве нет профиля для привязки';
            end if;
        else
            perform public.social_register(p_key, p_nick);
        end if;
        account := p_key;
        insert into beluvu_private.google_players(user_id, player_key) values (uid, account)
            on conflict do nothing;
        if not found then raise exception 'Профиль уже привязан к другому аккаунту Google'; end if;
        update public.players set pw_hash = null, pw_fails = 0, pw_locked_until = null where key_hash = account;
    end if;
    select nick into strict player from public.players where key_hash = account;
    return jsonb_build_object('key', account, 'nick', player);
end $$;
revoke all on function public.social_google(text,text,boolean) from public, anon;
grant execute on function public.social_google(text,text,boolean) to authenticated;

-- Older clients can still use their unlinked profiles, but cannot add a password after linking.
create function beluvu_private.block_linked_password() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    if new.pw_hash is not null and exists (
        select from beluvu_private.google_players where player_key = new.key_hash
    ) then raise exception 'Используйте вход через Google'; end if;
    return new;
end $$;
revoke all on function beluvu_private.block_linked_password() from public, anon, authenticated;
create trigger google_password_guard before update of pw_hash on public.players
for each row execute function beluvu_private.block_linked_password();

