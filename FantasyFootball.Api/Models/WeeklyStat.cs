namespace FantasyFootball.Api.Models;

public class WeeklyStat
{
    public long WeeklyStatId { get; set; }
    public string PlayerId { get; set; } = null!;
    public int Season { get; set; }
    public int Week { get; set; }
    public int? PassYards { get; set; }
    public int? PassTDs { get; set; }
    public int? RushYards { get; set; }
    public int? RushTDs { get; set; }
    public int? Receptions { get; set; }
    public int? RecYards { get; set; }
    public int? RecTDs { get; set; }
    public decimal? FantasyPointsPPR { get; set; }
    public DateTime IngestedAt { get; set; }

    public Player Player { get; set; } = null!;
}
