using Microsoft.EntityFrameworkCore;
using FantasyFootball.Api.Models;

namespace FantasyFootball.Api.Data;

public class FantasyDbContext : DbContext
{
    public FantasyDbContext(DbContextOptions<FantasyDbContext> options) : base(options) { }

    public DbSet<Player> Players => Set<Player>();
    public DbSet<WeeklyStat> WeeklyStats => Set<WeeklyStat>();
    public DbSet<MLModel> MLModels => Set<MLModel>();
    public DbSet<PlayerProjection> PlayerProjections => Set<PlayerProjection>();
    public DbSet<PlayerADPSnapshot> PlayerADPSnapshots => Set<PlayerADPSnapshot>();
    public DbSet<ModelHistoricalPrediction> ModelHistoricalPredictions => Set<ModelHistoricalPrediction>();
    public DbSet<PlayerTier> PlayerTiers => Set<PlayerTier>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        // Table name mappings — match these to whatever you name the tables in SSMS
        modelBuilder.Entity<Player>().ToTable("Players");
        modelBuilder.Entity<WeeklyStat>().ToTable("WeeklyStats");
        modelBuilder.Entity<MLModel>().ToTable("MLModels");
        modelBuilder.Entity<MLModel>().HasKey(m => m.ModelId);
        modelBuilder.Entity<PlayerProjection>().ToTable("PlayerProjections");
        modelBuilder.Entity<PlayerProjection>().HasKey(p => p.ProjectionId);
        modelBuilder.Entity<PlayerADPSnapshot>().ToTable("PlayerADPSnapshot");
        modelBuilder.Entity<PlayerADPSnapshot>().HasKey(a => a.AdpSnapshotId);
        modelBuilder.Entity<ModelHistoricalPrediction>().ToTable("ModelHistoricalPredictions");
        modelBuilder.Entity<ModelHistoricalPrediction>().HasKey(h => h.HistoricalPredictionId);
        modelBuilder.Entity<PlayerTier>().ToTable("PlayerTiers");
        modelBuilder.Entity<PlayerTier>().HasKey(t => t.TierAssignmentId);

        modelBuilder.Entity<WeeklyStat>()
            .HasIndex(w => new { w.PlayerId, w.Season, w.Week })
            .IsUnique();

        modelBuilder.Entity<PlayerProjection>()
            .HasIndex(p => new { p.PlayerId, p.ModelId, p.Season, p.Week })
            .IsUnique();

        modelBuilder.Entity<PlayerProjection>()
            .HasOne(p => p.Model)
            .WithMany(m => m.Projections)
            .HasForeignKey(p => p.ModelId);
    }
}
