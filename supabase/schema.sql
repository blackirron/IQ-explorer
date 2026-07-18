-- Run this once in your Supabase project's SQL Editor (left sidebar -> SQL Editor -> New query)

-- One row per user, created automatically on signup via the trigger below
create table profiles (
  id uuid references auth.users on delete cascade primary key,
  username text,
  total_points integer not null default 0,
  current_streak integer not null default 0,
  longest_streak integer not null default 0,
  last_activity_date date,
  created_at timestamptz not null default now()
);

-- One row per completed quiz
create table quiz_attempts (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users on delete cascade not null,
  score integer not null,
  category_breakdown jsonb not null,
  completed_at timestamptz not null default now()
);

-- One row per achievement a user has earned - unique constraint prevents duplicates
create table achievements (
  id uuid default gen_random_uuid() primary key,
  user_id uuid references auth.users on delete cascade not null,
  achievement_key text not null,
  earned_at timestamptz not null default now(),
  unique (user_id, achievement_key)
);

-- Row Level Security: users can only read/write their own data.
-- The backend uses the service_role key, which bypasses RLS entirely -
-- these policies matter if you ever call Supabase directly from the
-- frontend with the anon key.
alter table profiles enable row level security;
alter table quiz_attempts enable row level security;
alter table achievements enable row level security;

create policy "Users can view their own profile"
  on profiles for select using (auth.uid() = id);
create policy "Users can update their own profile"
  on profiles for update using (auth.uid() = id);

create policy "Users can view their own quiz attempts"
  on quiz_attempts for select using (auth.uid() = user_id);
create policy "Users can insert their own quiz attempts"
  on quiz_attempts for insert with check (auth.uid() = user_id);

create policy "Users can view their own achievements"
  on achievements for select using (auth.uid() = user_id);

-- Auto-create a profile row the moment someone signs up
create function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, username)
  values (new.id, split_part(new.email, '@', 1));
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- Public leaderboard view - only exposes what's needed for a leaderboard,
-- not full profile data
create view leaderboard as
  select username, total_points, current_streak
  from profiles
  order by total_points desc
  limit 50;
