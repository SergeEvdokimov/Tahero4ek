export type ExperienceSkill = {
  id: number;
  name: string;
};

export type ExperienceCard = {
  id: number;
  title: string;
  company: string;
  location: string;
  start_date: string;
  end_date: string | null;
  currently_working: boolean;
  duration_display: string;
  description: string;
  highlight: string;
  experience_type: string;
  experience_type_display: string;
  card_accent: string;
  document_count: number;
  skills: ExperienceSkill[];
  skills_total: number;
  url: string;
};

export type ExperienceListResponse = {
  count: number;
  page: number;
  page_size: number;
  num_pages: number;
  current_type: string | null;
  active_types: Record<string, number>;
  results: ExperienceCard[];
};

export type ExperienceDocument = {
  id: number;
  title: string;
  uploaded_at: string;
  size: number | null;
  filename: string;
  download_url: string;
  view_url: string;
};

export type ExperienceDetail = {
  id: number;
  title: string;
  company: string;
  location: string;
  start_date: string;
  end_date: string | null;
  currently_working: boolean;
  duration_display: string;
  description: string;
  highlight: string;
  experience_type: string;
  experience_type_display: string;
  card_accent: string;
  created_at: string;
  updated_at: string;
  skills: ExperienceSkill[];
  documents: ExperienceDocument[];
  share: { title: string; text: string };
};

export type ChessRating = {
  platform: string;
  platform_display: string;
  time_control: string;
  time_control_display: string;
  rating: number;
  peak_rating: number | null;
  games_played: number;
  win_rate: number | null;
  last_updated: string;
  is_active: boolean;
  rating_class: string;
};

export type ChessPuzzle = {
  platform: string;
  platform_display: string;
  puzzle_rating: number;
  peak_puzzle_rating: number | null;
  puzzles_solved: number;
  success_rate: number | null;
  last_updated: string;
};

export type FeaturedGame = {
  slug: string;
  title: string;
  date_played: string;
  opponent: string;
  result: string;
  result_display: string;
  platform: string;
  platform_display: string;
  time_control: string;
  time_control_display: string;
  my_accuracy: number | null;
  short_description: string;
  game_url: string | null;
  thumb_url: string | null;
};

export type ChessHomeResponse = {
  page_title: string;
  current_year: number;
  stats: {
    total_active_ratings: number;
    total_games: number;
    total_puzzles: number;
    avg_lichess_rating: number;
    avg_chesscom_rating: number;
    last_updated: string | null;
  };
  best_lichess: {
    platform: string;
    platform_display: string;
    time_control: string;
    time_control_display: string;
    rating: number;
  } | null;
  best_chesscom: {
    platform: string;
    platform_display: string;
    time_control: string;
    time_control_display: string;
    rating: number;
  } | null;
  lichess_ratings: ChessRating[];
  chesscom_ratings: ChessRating[];
  puzzles: ChessPuzzle[];
  featured_games: FeaturedGame[];
};

export type TimelinePoint = {
  date: string;
  created_at: string;
  rating: number;
  delta: number | null;
  event: string;
  type: string;
  type_display: string;
  platform: string;
  rating_type: string;
  platform_raw: string;
  rating_type_raw: string;
  games_played: number | null;
  win_rate: number | null;
  notes: string;
};

export type ChessTimelineResponse = {
  page_title: string;
  current_year: number;
  rating_history_exists: boolean;
  dropdown_options: { key: string; display: string }[];
  series: Record<
    string,
    {
      points: TimelinePoint[];
      stats: {
        total_records: number;
        rating_change: number;
        change_percentage: number;
        best_rating: number;
        worst_rating: number;
        best_date: string;
        worst_date: string;
      };
    }
  >;
  timeline_data: TimelinePoint[];
  current_ratings: {
    platform: string;
    platform_display: string;
    time_control: string;
    time_control_display: string;
    rating: number;
    games_played: number;
    win_rate: number | null;
  }[];
};

export type ChessTimelineEventsResponse = {
  count: number;
  page: number;
  page_size: number;
  num_pages: number;
  filters: {
    series: string;
    platform: string;
    rating_type: string;
  };
  results: TimelinePoint[];
};

export type GameCard = {
  slug: string;
  title: string;
  main_image_url: string | null;
  thumb_url: string | null;
  result: string;
  result_display: string;
  platform: string;
  platform_display: string;
  date_played: string;
  opponent: string;
  time_control: string;
  time_control_display: string;
  opening: string;
  short_description: string;
  my_rating: number | null;
  opponent_rating: number | null;
  rating_delta?: number | null;
  moves: number | null;
  my_accuracy: number | null;
};

export type ChessGamesListResponse = {
  count: number;
  page: number;
  page_size: number;
  num_pages: number;
  filters: {
    platform: string;
    result: string;
    time_control: string;
    search: string;
    sort: string;
  };
  filter_choices: {
    platform: [string, string][];
    result: [string, string][];
    time_control: [string, string][];
    sort: [string, string][];
  };
  results: GameCard[];
};

export type ChessGameDetail = {
  slug: string;
  title: string;
  date_played: string;
  opponent: string;
  opponent_rating: number | null;
  my_rating: number | null;
  result: string;
  result_display: string;
  result_color: string;
  rating_delta?: number | null;
  platform: string;
  platform_display: string;
  time_control: string;
  time_control_display: string;
  opening: string;
  moves: number | null;
  my_accuracy: number | null;
  opponent_accuracy: number | null;
  description: string;
  pgn: string;
  game_url: string | null;
  main_image_url: string | null;
  thumb_url: string | null;
  lichess: {
    id: string;
    color: "white" | "black" | null;
    embed_url: string;
  } | null;
  similar_games: {
    slug: string;
    title: string;
    date_played: string;
    platform: string;
    platform_display: string;
    result: string;
    result_display: string;
    opponent: string;
    my_rating: number | null;
    thumb_url: string | null;
  }[];
};
